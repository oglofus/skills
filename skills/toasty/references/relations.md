# Relations

## Define ownership and cardinality

The [relationship guide](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/relationships.md) separates the physical foreign key from navigation fields. The following pair uses a required child key and two lazy accessors. Use the same SQLite test setup as in [setup](setup.md), replacing its model definitions.

```rust
#[derive(Debug, toasty::Model)]
struct Artist {
    #[key]
    #[auto]
    id: u64,
    name: String,
    #[has_many]
    tracks: toasty::Deferred<Vec<Track>>,
}

#[derive(Debug, toasty::Model)]
struct Track {
    #[key]
    #[auto]
    id: u64,
    #[index]
    artist_id: u64,
    #[belongs_to]
    artist: toasty::Deferred<Artist>,
    title: String,
}
```

- [BelongsTo](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/belongs-to.md) lives on the child. By convention `artist` uses `artist_id` and references `id`. For composite keys use ordered lists such as `#[belongs_to(key = [org_id, artist_id], references = [org_id, id])]`. Match types and index the lookup. A child can declare this side alone.
- [HasMany](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/has-many.md) lives on the parent. Its direct inverse needs a matching belongs-to. Use `artist.tracks()` to scope reads and writes to that parent. Set a parent on creation through the scope, `artist: &artist` or `artist_id`.
- [HasOne](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/has-one.md) also needs a matching belongs-to and a unique child foreign key. `Deferred<Option<Profile>>` allows a parent without a profile. A required parent-side profile must be supplied at creation. The child key's nullability separately determines what happens when the link is removed.
- Pairing follows types. Disambiguate two links to the same parent with `#[has_many(pair = owner)]` or the corresponding inverse field.

## Load related data intentionally

With `db` initialized and tables created, this [preloading pattern](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/preloading-associations.md) fetches the collection for the selected parents. Keep the accessor parentheses and field access distinct.

```rust
let artist = toasty::create!(Artist { name: "Cedar" })
    .exec(&mut db)
    .await?;
toasty::create!(in artist.tracks() { title: "North" })
    .exec(&mut db)
    .await?;

let artists = Artist::all()
    .include(Artist::fields().tracks())
    .exec(&mut db)
    .await?;
assert_eq!(artists[0].tracks.get()[0].title, "North");
```

- `artist.tracks().exec(&mut db).await?` always issues a query. Doing this for every artist creates N+1 work. Include once on the parent query and read `artist.tracks.get()` synchronously. An include can require additional statements. Measure how they scale with parent count.
- `.get()` panics when unloaded. Use `.try_get()` for uncertain load state. On `Deferred<Option<T>>` the outer option distinguishes unloaded from loaded, and the inner option represents absence. A plain `Vec<Track>` relation loads eagerly. Break cycles with at least one deferred side.
- Filter parents with `Artist::fields().tracks().any(Track::fields().title().eq("North"))`. That predicate selects parents. It does not restrict which children are loaded by a separate include.

## Load one page at a time

Continue the previous example with a second artist of the same name. The small page size deliberately puts the tie across a page boundary. Process the items by iteration. On SQLite with Toasty 0.12.0, a full final page can still have a cursor that returns an empty page.

```rust
let second = toasty::create!(Artist { name: "Cedar" })
    .exec(&mut db)
    .await?;
toasty::create!(in second.tracks() { title: "East" })
    .exec(&mut db)
    .await?;

let mut page = Artist::all()
    .order_by((Artist::fields().name().asc(), Artist::fields().id().asc()))
    .include(Artist::fields().tracks())
    .paginate(1)
    .exec(&mut db)
    .await?;
let mut seen = Vec::new();
loop {
    for row in &page.items {
        for track in row.tracks.get() {
            seen.push((row.id, track.title.clone()));
        }
    }
    let Some(next) = page.next(&mut db).await? else { break };
    page = next;
}
assert_eq!(seen, vec![(artist.id, "North".into()), (second.id, "East".into())]);
```

An include can intentionally load a subset. In 0.12, an ordered include can use a per-parent limit followed by an optional offset. Call `limit` before `offset`. Keep a filtered or paged child list distinct from a complete collection in the calling code. See [cursor handling](queries.md).

## Model a join and check delete behavior

For [many-to-many](https://github.com/tokio-rs/toasty/blob/main/docs/guide/src/many-to-many.md) use a join model such as `Credit` with two indexed belongs-to keys. Use `#[key(artist_id, track_id)]` for one credit per pair or a separate identity for repeated credits. Store attributes like role on the join. Declare the direct `credits` relations, then `#[has_many(via = credits.track)]` on the artist and the reverse path on the track. Use `pair` for self-referential links.

A `via` path is read-only and returns distinct endpoints. Query the join rows when duplicates or roles matter. Mutate the join model to add or remove a credit. SQL supports traversal, preloading and projection of these paths. On DynamoDB, query the join records directly.

On 0.12.0 use `artist.tracks().insert(&track).exec(&mut db).await?` to link an existing child and `artist.tracks().remove(&track).exec(&mut db).await?` to unlink it. Older two-argument examples in the guide fail to compile on this release.

Before deleting a parent or calling `.remove`, check the child key. Toasty's engine can **delete a child with a required foreign key** when unlinked. With a nullable key and optional relation, it clears the key instead. Removing a join record leaves the opposite endpoint. Test both outcomes on representative rows. Raw SQL bypasses this engine behavior.

# Reading the mapping

[Français](README.md)

The source is NaviStorm/NovaOS. [sources.json](sources.json) pins each original SHA and branch, the projected tip before migration tooling and file counts at that tip. For each historical key, [history.json](history.json) maps every source ancestor to a projected SHA or null and a decision. One source revision can have different projections. The migration delivery commit adds new material with no corresponding monorepo commit.

| Decision | Meaning |
|---|---|
| projected | Component tree with ordered projected parents, collapsing duplicate or redundant ancestors. |
| unchanged | Full local selection unchanged. Reuse the projected tip. |
| outside | No component history at this point. |
| host-only | OD fix restricted to the Darwin files below. |
| frozen | Explicitly excluded shared commit. |
| external-evidence-or-dependency | Evidence or dependency retained at the original revision. |

Retained author and committer headers, dates, time zones and messages are byte-identical. Trees and parents affect the commit ID. Check any original signature on its original object. Retained files match their source bytes, with `components/LICENSE` relocated to the root. Port snapshots include the common base appropriate to their revision.

The publication filter removes material including binaries, personal paths and private evidence. A commit retained locally can consequently have an empty public diff. Some historical recipes depend on files retained at the original delivery. Reassemble from the pinned revision and replace old absolute paths in disposable setups only. Full maps of local-only work remain private.

## OD

The split uses `4b648031698f6855ee6caa88458ef1f2d27b9ed5`. Shared change `33bfa7c67cc805b56ccb81619774ee54005b2fcb` remains frozen. Only host.rs and platform.rs revisions from 4879391f, f822baba and c8957b28 are taken in order. The last changes host.rs only. All other OD files, including args.rs, engine.rs and float.rs, stay at the parent. Full IDs are in the map. The eight separate I/O fixtures have their own [source record](../tests/od-io/sources.json). None of these eight paths changed in the frozen commit.

Historical tip dd1591fe retains later reports. Old signed packets and measurements do not qualify the new ELF. Fourteen original private archive digests were checked. The new signed tests use a synthetic genesis and the historical laboratory kernel. Ordinary rights remain unchanged.

## CUT

The first two links identify archived projections. The third opens the exact tree retained by the archive tag. See [recovery instructions](restoration.md).

[sources/cut](https://github.com/NovaOS-Foundation/NovaCoreUtils/blob/543aeb997dc2edca011e4ed5123c615a3c9eeb27/provenance/sources.json#L44-L50) projects the initial release. [sources/cut-bancs-v0300](https://github.com/NovaOS-Foundation/NovaCoreUtils/blob/543aeb997dc2edca011e4ed5123c615a3c9eeb27/provenance/sources.json#L51-L57) projects ARC-027. Both original manifests were checked against 72 and 138 entries respectively. See [digests](cut.json). [lab/cut-main](https://github.com/NovaOS-Foundation/NovaCoreUtils/tree/d6f459e64b48bb3dfc6ef068b39308d23c481cfc) isolates the main adaptation. Its old lock omitted a dependency. The offline resolution replaces the lock only in the scratch copy. Ordinary admission remains unavailable.

## Rollback

Stop consuming the extracted repository. Resume the unchanged monorepo and its refs. Check expected IDs and local changes first. Avoid rewriting refs or restoring saved indexes in place. Private evidence and independent recovery instructions stay off GitHub. Authority transfer and the next migration require an engineering decision.

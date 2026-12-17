# ANEIRA betrayal recovery release intake — review only

This commit is a release-intake checkpoint, **not** the manufactured technology or an active production integration. The original repaired package remains authoritative. Do not merge or deploy this branch as an implementation.

Target production branch: `aneira-postgres-migration`.
Observed production source head: `f429fe541df487495775ad6c235ff87a583efe51`.
The complete binary-inclusive patch is `ANEIRA_Betrayal_Release.patch.gz` (downloaded separately from the ChatGPT handoff).
SHA-256: `56166001eac923a59f70408ec181f5f3c46d6dab4417032f81bb0463216f75f9`.

The patch contains the exact repaired 26-file release overlay, 17 original stereo WAVs, original Python engines, and a two-file bootstrap/dependency modification. It uses the neutral provisional label "Betrayal Recovery" and inserts a link beside the original Stillness Key at /betrayal-recovery. The four-channel reference and MP4 research materials are preserved in the separate repaired archive. The proposed final branded name remains unapproved.

From a clean checkout of this review branch, place the downloaded patch outside the repository:
```sh
python release_preflight/verify_and_import.py /absolute/path/ANEIRA_Betrayal_Release.patch.gz
python release_preflight/verify_and_import.py /absolute/path/ANEIRA_Betrayal_Release.patch.gz --apply
```

The preflight checks the precise patch digest, branch, existing source blob IDs and Git apply compatibility. It will not push, deploy or overwrite existing content. Run the authoritative package tests and full ANEIRA regression suite after applying. Actual PostgreSQL, member authentication, network/CSP, Safari/mobile layout, Render memory and deployment verification are still required. No therapeutic efficacy claim is made.

Local prior verification: 11 adapter tests passed, five isolated Chromium groups passed, binary patch reapplied and all 26 included payload files verified byte-identical. The full remote checkout and live member environment were not available. This branch deliberately does not modify existing application code, requirements, homepage, Stillness Key, production configuration or Render.

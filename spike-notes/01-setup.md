# 01 — weavon setup (t_9aceade3)

- Worktree: /home/user/code/gens-togata.weavon-pdf
- Branch: spike/weavon-pdf (off main @ 8af2944). main, tags, releases untouched.
- Method: prebuilt release binary via https://weavon.org/install.sh (read in full first; it
  downloads the GitHub release tarball, verifies SHA-256, test-runs it, installs to ~/.local/bin).
  No cargo build, so no cargo/BuildKit pruning needed.
- x86_64 confirmation:
  - `uname -m` -> x86_64
  - GitHub API release v0.2.0 has asset weavon-v0.2.0-x86_64-unknown-linux-gnu.tar.gz (6,920,710 B)
  - `file ~/.local/bin/weavon` -> ELF 64-bit LSB pie executable, x86-64, dynamically linked, stripped
- `weavon --version` -> `weavon 0.2.0` (compatible with Pandoc 3.13; features +server +lua; MIT OR Apache-2.0)
- Trivial test: `weavon --pdf-engine=embedded spike-notes/trivial.md -o spike-notes/trivial.pdf`
  -> exit 0; 11,662 B, 1 page, PDF 1.7, Producer "Weavon Embedded PDF Engine" (pdfinfo).
- Disk (/ and home are the same filesystem, /dev/nvme0n1p3, 938G): before 94G free (826G used, 90%);
  after 94G free (826G used, 90%).
- Footprint: binary 13,695,232 B (~13 MB) at ~/.local/bin/weavon; only libc/libm/libgcc_s needed. No other deps.
- Note: weavon writes the output file only with -o; `weavon doctor` not run.

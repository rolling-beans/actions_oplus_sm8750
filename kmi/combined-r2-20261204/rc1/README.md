# OnePlus 13 combined-r2 RC1

The release-candidate branch is release-candidate/combined-r2-20261204.
It integrates the audited research tree at 0eae9718, based on the
existing master 553f6ba0, without updating master or the research ref.
The main AOSP workflow on this branch is a manual-only, fixed combined-r2
build for the previously tested ReSukiSU-labelled BakaSU configuration.
Other experimental or production option combinations are not admitted
by this RC contract.

The build recipe fingerprint remains byte-for-byte identical to the
successful combined-r2 build (run 47209903321). All source revision
pins, ports, Clang r614150, ccache-ECS 4be18dd, AFDO, build-tools, BORE
5.9.7, LRNG v60, and VPNHide Next 3.0.1 are unchanged. The only
branch-specific change in the combined gate is the expected ECS
version stamp: its pinned upstream implementation embeds the actual
workflow branch and commit, not solely the ECS source commit.

No fresh control compilation. Verify pinned control artifact 15766539176
and exact reviewed input/source/config/object/linked/BTF contract.
After the actual Image has linked, run all 37 paired predicates inside
the build job. Verify the Image SHA-256 against its evidence and validate
the ARM64 Image header. Only then transfer Image plus an admission
record to the second job. Independently re-evaluate the exact combined
gate in that job. The packager also re-evaluates the gate and requires
the entire transferred approval record (including run, attempt, commit
and Image hash) to match before creating any package.

## Installer

Pin palazik/AnyKernel3 fcb882bee47bba5efd4076f8d5c2a00609c533fd,
tree 604a903df9c86fdb7eb05672395995f980897b73. All 12 non-hidden
payload files match the earlier master-run installation artifact
15692636483 by Git blob and SHA-256, with identical Unix modes.
The explicit allowlist excludes zram.zip, kpn.zip and all other
optional modules; the earlier package did not contain them.
An isolated checkout sets umask 022 so file modes match the contract;
the VPS default umask 0077 initially revealed a mode mismatch, not
content corruption. The packager validates every ZIP member, hash,
mode and archive inventory after writing, and publishes SHA256SUMS
and rc1-manifest.json alongside the final ZIP. The zip comment marks
the artifact UNTESTED RC1 for the owner's PJZ110. The unchanged historical
installer has do.devicecheck=0; the label is not an enforced model
check. Do not treat the ZIP as approved for other models.

## Validation and limitations

129 unit tests (109 existing, 20 new RC packaging checks), actionlint,
and replay of the actual combined CI report (37/37, exact JSON) pass.
The pinned AnyKernel3 checkout was independently verified on the VPS.
A full approval/transfer/package integration fixture using actual
previous evidence metadata, synthetic RC identity and nonbootable
dummy Image passed; a wrong run attempt was rejected before packaging.
The fixture is private and not a real kernel or user artifact.
Fresh RC CI remains necessary. The package will not be published as a
GitHub Release or sent to Telegram. No device action or flashing is
authorized. The previous firmware snapshot was not refreshed; a new
live-state and recovery-readiness check should precede any boot test.
The control artifact expires 2027-01-02. Runner OS and ECS downloaded
build dependencies are not fully reproducible; record the actual
binary identity and require exact measured KMI/source contract.

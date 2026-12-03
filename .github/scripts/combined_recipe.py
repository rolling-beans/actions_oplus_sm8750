"""Exact selector extension of the previously pinned build recipe.

Legacy profiles retain their original recipe fingerprint. Combined mode is
also checked against its own raw recipe fingerprint. No generic rewriting of
shell text or environment variables is allowed.
"""
EXTENSIONS = (
    ("matrix.profile == 'ccache-refresh' && '/usr/local/bin/ccache clang'",
     "(matrix.profile == 'ccache-refresh' || matrix.profile == 'combined-r2') && '/usr/local/bin/ccache clang'", 1),
    ("matrix.profile == 'clang-r614150' && 'clang-r614150'",
     "(matrix.profile == 'clang-r614150' || matrix.profile == 'combined-r2') && 'clang-r614150'", 1),
    ("matrix.profile == 'clang-r614150' && 'f2a51799ed27862d57ebe4e6411f4d6b41f89dd7'",
     "(matrix.profile == 'clang-r614150' || matrix.profile == 'combined-r2') && 'f2a51799ed27862d57ebe4e6411f4d6b41f89dd7'", 1),
    ('if [[ "$EXP_PROFILE" == ccache-refresh ]]; then',
     'if [[ "$EXP_PROFILE" == ccache-refresh || "$EXP_PROFILE" == combined-r2 ]]; then', 2),
    ("        if: matrix.profile == 'ccache-refresh'\n",
     "        if: matrix.profile == 'ccache-refresh' || matrix.profile == 'combined-r2'\n", 1),
    ("        if: matrix.profile == 'zstd-160'\n",
     "        if: matrix.profile == 'zstd-160' || matrix.profile == 'combined-r2'\n", 1),
    ("        if: matrix.profile == 'lz4-1111'\n",
     "        if: matrix.profile == 'lz4-1111' || matrix.profile == 'combined-r2'\n", 1),
    ("        if: inputs.experiment == 'lz4-1111'\n",
     "        if: inputs.experiment == 'lz4-1111' || inputs.experiment == 'combined-r2'\n", 1),
    ('          if [[ "${{ inputs.experiment }}" == zstd-160 ]]; then',
     '          if [[ "${{ inputs.experiment }}" == zstd-160 || "${{ inputs.experiment }}" == combined-r2 ]]; then', 2),
    ('          if [[ "${{ inputs.experiment }}" == lz4-1111 ]]; then',
     '          if [[ "${{ inputs.experiment }}" == lz4-1111 || "${{ inputs.experiment }}" == combined-r2 ]]; then', 3),
    ('          python3 ci-tools/.github/scripts/lz4_r2.py record kernel_workspace/common experiment-evidence "$EXP_PROFILE"',
     '          python3 ci-tools/.github/scripts/lz4_r2.py record kernel_workspace/common experiment-evidence "${{ matrix.profile == \'combined-r2\' && \'lz4-1111\' || matrix.profile }}"', 1),
    ('          # Check the resolved configuration and pass the profile via the\n',
     '          if [[ "$EXP_PROFILE" == combined-r2 ]]; then\n            python3 "$GITHUB_WORKSPACE/ci-tools/.github/scripts/combined_admission.py" config "$CFG"\n          fi\n\n          # Check the resolved configuration and pass the profile via the\n',1),
    ('          test -s experiment-evidence/build-tools-files.sha256\n',
     '          test -s experiment-evidence/build-tools-files.sha256\n          if [[ "$EXP_PROFILE" == combined-r2 ]]; then\n            sha256sum --check experiment-evidence/ccache-binary.sha256\n          fi\n',1),
)
def extend(text):
    for before,after,count in EXTENSIONS:
        if text.count(before)!=count:
            raise ValueError("unexpected selector anchor: "+before)
        text=text.replace(before,after)
    return text

def legacy_text(text):
    if "          - combined-r2\n" not in text:
        return text
    # Undo exactly the explicitly approved selector/combined-only extensions.
    for before,after,count in reversed(EXTENSIONS):
        if text.count(after)!=count:
            raise ValueError("combined recipe extension drift: "+after)
        text=text.replace(after,before)
    return text

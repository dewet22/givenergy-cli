# Changelog

All notable changes to this project will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/) and the
project adheres to [Semantic Versioning](https://semver.org/). Sections are
generated at release time by `scripts/release.py generate`, which walks
`git log <last-v-tag>..HEAD` and buckets entries by conventional-commit
prefix. A per-commit `Changelog: <section>` or `Changelog: skip` git
trailer overrides the automatic bucketing.

## [1.9.0] - 2026-12-22

### ✨ Added

- add gated Gen 3 export limit command ([b2512b6](https://github.com/dewet22/givenergy-cli/commit/b2512b68171f6b1c8b35a5d6f1eff3c4c259fa60))

### 🐛 Fixed

- correct ruff PostToolUse hook matcher ([2c0a3c4](https://github.com/dewet22/givenergy-cli/commit/2c0a3c45728874bab5b8eab8edc2553fd6f3c886))
- still refresh telemetry when a config read fails ([88da2f4](https://github.com/dewet22/givenergy-cli/commit/88da2f482a0c6caa0749456bdf075b2195125e33))
- keep config read failures when the telemetry refresh fails ([9b5c9c8](https://github.com/dewet22/givenergy-cli/commit/9b5c9c8fd1d416b28f63741abaf2a7c9cf41164e))
- hold write controls until the cached topology is confirmed ([1e6f2d6](https://github.com/dewet22/givenergy-cli/commit/1e6f2d6ba7806d05178e7f9e5e44e6c07f19b0ea))
- keep the topology confirm retry from racing or crashing the TUI ([1e88a85](https://github.com/dewet22/givenergy-cli/commit/1e88a85e6061ef9d87336a2fe7990d70a628492c))
- warn once for an unrecognised model during the topology confirm ([8f597a2](https://github.com/dewet22/givenergy-cli/commit/8f597a2eecbe657ad5b8d1eb0556f52209b3f429))

### 🔧 Maintenance

- bump actions/upload-artifact from 4.6.2 to 7.0.1 ([4896224](https://github.com/dewet22/givenergy-cli/commit/48962243bc822ec83a22140a3c5b6c527cf8b061))
- bump softprops/action-gh-release from 3.0.0 to 3.0.1 ([4c2a8fc](https://github.com/dewet22/givenergy-cli/commit/4c2a8fc86659410df1149a2cc3d2201c812578f9))
- bump actions/download-artifact from 4.3.0 to 8.0.1 ([5cd524b](https://github.com/dewet22/givenergy-cli/commit/5cd524baedc4ab108e643c2c92874c2860d25388))
- bump astral-sh/setup-uv from 7.6.0 to 8.3.2 ([0d6b9e4](https://github.com/dewet22/givenergy-cli/commit/0d6b9e4d8e286cf77e17ec97b2d1c7b45bfdc19c))
- drop the retired check-inbox.sh Stop hook ([1d743d7](https://github.com/dewet22/givenergy-cli/commit/1d743d772c6c6b075e6661697869cff4a297b997))
- drop obsolete uv prerelease setting ([464bc44](https://github.com/dewet22/givenergy-cli/commit/464bc4406e96a864d57d358b4c8fd28464fb8459))
- add review bar ([fd38d9a](https://github.com/dewet22/givenergy-cli/commit/fd38d9a28e9b2221fbb53b4031c3b5805c9877c2))
- run lint and tests on pull requests ([eb879bf](https://github.com/dewet22/givenergy-cli/commit/eb879bf393d7ae7f65dbcfa87deb33e6ffa5ce3f))
- switch Dependabot to the uv ecosystem and ignore givenergy-modbus ([fa25b95](https://github.com/dewet22/givenergy-cli/commit/fa25b953221fa47a028c859189b5bd0e82d8cbcb))
- bump givenergy-modbus to 2.17.0 and widen typer to <0.28 ([6e32b55](https://github.com/dewet22/givenergy-cli/commit/6e32b559eb0cc62e5f91d501a8e31aa6a8b4e22c))
- use setup-uv v8.3.2 in the tests workflow ([6b21160](https://github.com/dewet22/givenergy-cli/commit/6b2116097cf78693de50a5648233d0f0416a9b4c))
- disable typer's forced terminal output under CI ([ab0f1fd](https://github.com/dewet22/givenergy-cli/commit/ab0f1fd44ef6f68e6cae33d013bc571811cf7837))
- reword conftest comment that trips the type-comment hook ([d25879a](https://github.com/dewet22/givenergy-cli/commit/d25879ac8dbbf204cd05dba74d37ea88ab4b305b))
- run check-ast and debug-statements hooks on Python 3.14 ([13d6e57](https://github.com/dewet22/givenergy-cli/commit/13d6e578587ee42cb4f6a9a47593a130a3f01753))
- bump softprops/action-gh-release from 3.0.1 to 3.1.0 ([b63d7bb](https://github.com/dewet22/givenergy-cli/commit/b63d7bb182e21accb0b5d9510ae68830c53e7a74))
- bump pypa/gh-action-pypi-publish from 1.14.0 to 1.14.3 ([4f9a4a4](https://github.com/dewet22/givenergy-cli/commit/4f9a4a48d6053d417ee041615940803c5d630db9))
- bump actions/checkout from 6.0.3 to 7.0.1 ([52e9c01](https://github.com/dewet22/givenergy-cli/commit/52e9c018d2f98f630fac53af8353bba6266e7430))
- adopt ruff 0.17 with an explicit lint rule set ([23f3bc1](https://github.com/dewet22/givenergy-cli/commit/23f3bc139961803621cffced3f19a8d267c3f340))
- refresh prek hooks and tidy hook and Dependabot names ([4a93865](https://github.com/dewet22/givenergy-cli/commit/4a93865e1aa09d0de6eb6b72dd713fb4c33af7c4))
- drop AGENTS.md rules now managed in global agent config ([9fa127b](https://github.com/dewet22/givenergy-cli/commit/9fa127b45a2b809efcf4129c326f2309781a1891))
- bump actions/download-artifact from 8.0.1 to 8.0.2 ([6c2095c](https://github.com/dewet22/givenergy-cli/commit/6c2095c497d1ca886e2d98842c651ebbcba05789))
- bump actions/upload-artifact from 7.0.1 to 7.0.2 ([3559a62](https://github.com/dewet22/givenergy-cli/commit/3559a62b4d1bfd7631ae0ef6108591ecdb826b77))
- bump astral-sh/setup-uv from 8.3.2 to 10.4.2 ([2c6198c](https://github.com/dewet22/givenergy-cli/commit/2c6198cbf73b889eca9cedbec1f37e71b392fb47))
- bump the uv-direct group with 6 updates ([84627ac](https://github.com/dewet22/givenergy-cli/commit/84627ac15ad59149b910c30219ae8e28df51910e))
- isolate the capabilities cache per test ([b62b904](https://github.com/dewet22/givenergy-cli/commit/b62b90463ddb66b8e3aea657ce28c322f42fb887))

## [1.8.0] - 2026-07-10

### ✨ Added

- derive capabilities from probe dumps via from_caches ([52413db](https://github.com/dewet22/givenergy-cli/commit/52413db75ce9c325a81c36ee017487e29d154d85))
- default to compact output; add --visual for the decoded table ([db8fc07](https://github.com/dewet22/givenergy-cli/commit/db8fc0721c009618b1ab91d8ea24639359d9cb49))
- add --spec and --sentinel seeding modes (#88) ([5ed2643](https://github.com/dewet22/givenergy-cli/commit/5ed2643825ac2aca9528f497f0af687834af75b6))

### 🐛 Fixed

- fall back to raw on unrecognised model code, not just missing identity ([1485d39](https://github.com/dewet22/givenergy-cli/commit/1485d39dd9959be63558a52c2630b3847ced7c92))

### 🔧 Maintenance

- pin givenergy-modbus ==2.10.3 (exact) + migrate deprecated setters ([9e44813](https://github.com/dewet22/givenergy-cli/commit/9e448133383965cebfb7cc921818dd6ae0e1d672))
- spec for offline capability derivation from captures ([19fff6a](https://github.com/dewet22/givenergy-cli/commit/19fff6a48082c2f4d20dca64e977d69a7a2e3f85))
- run the mypy hook under python3.14 so it type-checks registers.py ([fa25517](https://github.com/dewet22/givenergy-cli/commit/fa255174a1b4fc55b9eb5ae08567a5044c4823fb))
- add a Supported hardware section ([c31151f](https://github.com/dewet22/givenergy-cli/commit/c31151fcc667d8189172e31191dd04577585ac81))
- remove the givenergy-modbus bump workflow ([5f8e0b2](https://github.com/dewet22/givenergy-cli/commit/5f8e0b2e777b00beaa465f7dbadc7ad1c4e43459))
- bump givenergy-modbus to 2.11.0; filter #213 meter placeholders (#85) ([9735534](https://github.com/dewet22/givenergy-cli/commit/9735534cc5c7c7ba5ad3a6908a559715385fe3f8))
- bump givenergy-modbus to 2.11.1 (redactor fail-closed fix) (#87) ([149839d](https://github.com/dewet22/givenergy-cli/commit/149839d743ae7e9266d91c3ff4e6629bfb538dcd))

## [1.7.2] - 2026-06-25

### ✨ Added

- opt-in feature flags via --enable / GIVENERGY_FEATURES; bump modbus to >=2.5.11 (#74) ([d4feb07](https://github.com/dewet22/givenergy-cli/commit/d4feb07a97ec94e370819d885bee903903858e77))

## [1.7.1] - 2026-06-24

### 🐛 Fixed

- migrate off deprecated e_inverter_out_total accessor (#72) ([47227e4](https://github.com/dewet22/givenergy-cli/commit/47227e4f1060e3b123b860ffa89aea64c3bcd09b))
- require givenergy-modbus >=2.5.5 for EMS managed-inverter serial disambiguation (#73) ([a262321](https://github.com/dewet22/givenergy-cli/commit/a2623215b9c730e4602e8646a49b4d93947be2bb))

## [1.7.0] - 2026-06-17

### 🔧 Maintenance

- use modbus 2.4.0 to_compact/parse_compact (#71) ([8913250](https://github.com/dewet22/givenergy-cli/commit/8913250865154fad0c914c3cd24abca0b3bd7d90))

## [1.6.0] - 2026-06-17

### ✨ Added

- interactive REPL with a reconstructed plant (#70) ([0820097](https://github.com/dewet22/givenergy-cli/commit/082009762986bbd744dd021352754461c4bc3420))

## [1.5.2] - 2026-06-17

### 🐛 Fixed

- keep compact hex lines unwrapped (#69) ([6818f1b](https://github.com/dewet22/givenergy-cli/commit/6818f1bb72d2dde254f9199593d28d3cb7434491))

## [1.5.1] - 2026-06-17

### ✨ Added

- add --compact/--terse hex-dump output (#68) ([1a3b738](https://github.com/dewet22/givenergy-cli/commit/1a3b7385aba3dd5383855e63e3a5206f4f752ee7))

### 🐛 Fixed

- fetch full history in release checkout; backfill changelog (#67) ([5e68891](https://github.com/dewet22/givenergy-cli/commit/5e688912e770c94b5aa2c9d4c971b13aa08b51ab))

## [1.5.0] - 2026-06-10

### ✨ Added

- reconnect across dropped and quiet streams (#60) ([a9e14f5](https://github.com/dewet22/givenergy-cli/commit/a9e14f5684d6294998a3c95ee2faaf3d08c02590))
- Glance/Flow/Analyst views mirroring the HASS dashboards (#61) ([f9ba267](https://github.com/dewet22/givenergy-cli/commit/f9ba267f846691808964900ba8d3f05bccd4d89b))
- cache PlantCapabilities per host for faster startup (#62) ([2ef6361](https://github.com/dewet22/givenergy-cli/commit/2ef636100cbea81bc46dc7b7b4e1ab4b4b8d0466))
- Controls view — write inverter commands behind --allow-writes (#64) ([ae7fc5d](https://github.com/dewet22/givenergy-cli/commit/ae7fc5d5657a9a565265a9d97fa4f9f6cea1f97d))

### 🔧 Maintenance

- de-advertise the coordination inbox surface (#224 H3) (#63) ([85661f7](https://github.com/dewet22/givenergy-cli/commit/85661f7467612eed824d6e931d739595c9d86ce5))
- bump givenergy-modbus lock to 2.2.0rc6 (#65) ([04c9b90](https://github.com/dewet22/givenergy-cli/commit/04c9b9073d450f78a386eed87750939b3ac8deac))
- require givenergy-modbus 2.2.0 final (#66) ([9a79126](https://github.com/dewet22/givenergy-cli/commit/9a791260156fa58db618d9baa0c1178f931d7e83))

## [1.5.0rc1] - 2026-06-10

### ✨ Added

- redact serial numbers by default for share-safe output (#50) ([252806c](https://github.com/dewet22/givenergy-cli/commit/252806c475b12c3a73e7e019e98fc1f174eb598f))

### 🐛 Fixed

- bump givenergy-modbus to 2.1.5, widen typer to <0.27.0 (#49) ([3f227d4](https://github.com/dewet22/givenergy-cli/commit/3f227d4e371520bb7cb5844efe2184b92cbdfef4))
- escape untrusted strings, guard imports, honest capture wording (#54) ([b042611](https://github.com/dewet22/givenergy-cli/commit/b0426117c90d9363a88ff2195dc4083f3be2ae3d))
- create export/capture output files owner-only (0o600) (#56) ([5ca9995](https://github.com/dewet22/givenergy-cli/commit/5ca9995a1b2f06455d81b2c2d307d63e1b0e6b66))
- track givenergy-modbus 2.2.0rc4 (#59) ([ec7bc8f](https://github.com/dewet22/givenergy-cli/commit/ec7bc8f293dc94a1c18eea230850e5df89115034))

### 🔧 Maintenance

- formalise agent coordination inbox protocol ([2d766f8](https://github.com/dewet22/givenergy-cli/commit/2d766f831564349c5d8132cc83cbf964b8be558c))
- move check-inbox.sh to shared ~/.claude-personal/scripts/ ([3606b91](https://github.com/dewet22/givenergy-cli/commit/3606b914b46413be79ba102a0c5e20c0af920d39))
- document GitHub bot-vs-user identity split in AGENTS.md ([d0be185](https://github.com/dewet22/givenergy-cli/commit/d0be185d600b6d1a678a6058ae3c468a2a00b211))
- point bot gh actions at $CLAUDE_CONFIG_DIR/gh-env ([28a94ab](https://github.com/dewet22/givenergy-cli/commit/28a94ab18619e672e0e59e81dd6401e87f67e9b0))
- document prek hooks, testing patterns, and release preview in AGENTS.md ([f4502ae](https://github.com/dewet22/givenergy-cli/commit/f4502ae8cb2a935f26c85e192e16fd601f04cb12))
- add 1.4.0 release notes ([de57da7](https://github.com/dewet22/givenergy-cli/commit/de57da7f84f74f88c00ed59c9efef6faba079dbb))
- publish audit document and add disclosure policy (#52) ([f65ede1](https://github.com/dewet22/givenergy-cli/commit/f65ede1e6156f5700176befc8be99bdf8cde21e9))
- SHA-pin actions, env-indirect version, validate dispatch input (#53) ([b5f5145](https://github.com/dewet22/givenergy-cli/commit/b5f51450cdf3f98ede2aafc62f08cdd8cffbaae6))
- document threat model and fix stale capture wording (#55) ([a060953](https://github.com/dewet22/givenergy-cli/commit/a060953301d74bd67073f17fce9eea6b1be597a3))
- add scheduled + per-PR dependency vulnerability audit (#57) ([d757563](https://github.com/dewet22/givenergy-cli/commit/d75756396b5ff4c8bc3d97beae523e676e5a2269))
- split release into build and publish jobs (#58) ([5b3e301](https://github.com/dewet22/givenergy-cli/commit/5b3e30159cd914013c5e5bd0f43ba45c9e198667))

## [1.4.0] - 2026-06-02

### ✨ Added

- add mock-server command to replay captures as a fake plant ([cafbd50](https://github.com/dewet22/givenergy-cli/commit/cafbd5066506209165dbf66064ab0a34d5062c2e))
- add --log-level to mock-server (shared with tui via GIVENERGY_LOG_LEVEL) ([a2f5107](https://github.com/dewet22/givenergy-cli/commit/a2f510794adf172f8cbfe11f20f39722e87293f5))

### 🐛 Fixed

- harden mock-server per review feedback ([ab658d3](https://github.com/dewet22/givenergy-cli/commit/ab658d3dbb17c5b94b2011e4e3b9950df715f4ee))

### 🔧 Maintenance

- bump givenergy-modbus to >=2.1.0b12 ([a429d04](https://github.com/dewet22/givenergy-cli/commit/a429d0430812c94f7b9c85632ed881639d87ee0a))

## [1.3.0] - 2026-06-01

### ✨ Added

- accept hex addresses for probe --base and --device ([127ec91](https://github.com/dewet22/givenergy-cli/commit/127ec919b808b41539d09ea583d2b00cde5809ba))

### 🐛 Fixed

- handle pre-parsed int in _parse_int; address review feedback ([79d36c7](https://github.com/dewet22/givenergy-cli/commit/79d36c72072b13793b5bc63c709cb106958f1159))

### 🔧 Maintenance

- use 0x10000/0xffff hex literals in probe range check ([a0371ac](https://github.com/dewet22/givenergy-cli/commit/a0371ac4c132a55b95f30a597c5181e38de9ed43))

## [1.2.0] - 2026-06-01

### ✨ Added

- bump to givenergy-modbus 2.1, add AGENTS.md ([d3a2184](https://github.com/dewet22/givenergy-cli/commit/d3a21849370af6e6b50597943195684570729a15))

## [1.1.0] - 2026-06-01

### 🔧 Maintenance

- update README — add capture/probe commands, reorder usage section ([34e58c7](https://github.com/dewet22/givenergy-cli/commit/34e58c72ef9ece9b3224addab2e375922e7e9130))

## [1.0.0] - 2026-05-22

### 🔧 Maintenance

- align README Python requirement with pyproject (3.14+) (#11) ([238b87c](https://github.com/dewet22/givenergy-cli/commit/238b87c2da52ee24acc178088a4467be47934f76))

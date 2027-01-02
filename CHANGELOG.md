## 2024-08-31 (v0.6.1)

  * Fix bug in channel profile store: while it would not happen in practice, 
    downstream and upstream channels with same number would cause messages to be kept
    while channel would be gone for their channel type.
  * Improved tests of channel profile store.
  * **removed `modem_downstream_errors` and `modem_upstream_timeouts`.

## [0.9.2](https://github.com/rknightion/sagemcom-f3896-py/compare/v0.9.1...v0.9.2) (2027-01-02)


### Build & CI

* combine small PR checks via rknightion/.github v1.72.0 ([#397](https://github.com/rknightion/sagemcom-f3896-py/issues/397)) ([eb90c48](https://github.com/rknightion/sagemcom-f3896-py/commit/eb90c4895022fe84d769633fa908cf3e33ff0657))
* publish release candidates only after the image succeeds ([#393](https://github.com/rknightion/sagemcom-f3896-py/issues/393)) ([a8f5a32](https://github.com/rknightion/sagemcom-f3896-py/commit/a8f5a32d848fcc0ec6cc9058c186a69a9caad4e5))

## [0.9.1](https://github.com/rknightion/sagemcom-f3896-py/compare/v0.9.0...v0.9.1) (2026-12-30)


### Bug Fixes

* resolve modem settings at exporter invocation ([#390](https://github.com/rknightion/sagemcom-f3896-py/issues/390)) ([0c13ab8](https://github.com/rknightion/sagemcom-f3896-py/commit/0c13ab8b3688b0cddf7b8b9a6c2b043bbf6aeda9))

## [0.9.0](https://github.com/rknightion/sagemcom-f3896-py/compare/v0.8.3...v0.9.0) (2026-12-29)


### Features

* expose the result of the last modem scrape ([#385](https://github.com/rknightion/sagemcom-f3896-py/issues/385)) ([5bb8f62](https://github.com/rknightion/sagemcom-f3896-py/commit/5bb8f62d6898982033ba76e26e5d3f989056e77b))


### Documentation

* clarify modem compatibility and quick start ([#373](https://github.com/rknightion/sagemcom-f3896-py/issues/373)) ([2a8afbd](https://github.com/rknightion/sagemcom-f3896-py/commit/2a8afbd3d397a50b1e1bf10d9f2a3f098fc31adb))


### Build & CI

* **release:** dispatch release-please after auto-merge ([#369](https://github.com/rknightion/sagemcom-f3896-py/issues/369)) ([d0f2ab1](https://github.com/rknightion/sagemcom-f3896-py/commit/d0f2ab12cf9f4fb764a040babaa87a0275569827))
* scope CodeQL and Docker Security triggers to relevant paths ([#382](https://github.com/rknightion/sagemcom-f3896-py/issues/382)) ([f132767](https://github.com/rknightion/sagemcom-f3896-py/commit/f1327679b376949ff7ee46247d04ce9abfba0cb7))

## [0.8.3](https://github.com/rknightion/sagemcom-f3896-py/compare/v0.8.2...v0.8.3) (2026-12-26)


### Bug Fixes

* **cli:** fix logs JSON/BBCode output, read-only password handling, and global flags ([#357](https://github.com/rknightion/sagemcom-f3896-py/issues/357)) ([f0274f4](https://github.com/rknightion/sagemcom-f3896-py/commit/f0274f47326dee3d9c39a424c92c96a53df03dac))
* **exporter:** decouple event-log pruning, add /-/healthy & signal shutdown, and avoid blocking unauth telemetry ([#354](https://github.com/rknightion/sagemcom-f3896-py/issues/354)) ([96ead4b](https://github.com/rknightion/sagemcom-f3896-py/commit/96ead4b83136bd1a3c973036ee8e677d6d962b6b))
* **templates:** escape modem event log fields in HTML table cells ([#359](https://github.com/rknightion/sagemcom-f3896-py/issues/359)) ([b055b35](https://github.com/rknightion/sagemcom-f3896-py/commit/b055b353001dceacd854b1e287fd6057d47a0dd0))
* **web:** add HTML5 document structure, landmarks, and semantic log table markup ([#352](https://github.com/rknightion/sagemcom-f3896-py/issues/352)) ([6a726c8](https://github.com/rknightion/sagemcom-f3896-py/commit/6a726c83072c2a68da043a4003540723f427a394))

## [0.8.2](https://github.com/rknightion/sagemcom-f3896-py/compare/v0.8.1...v0.8.2) (2026-12-26)


### Bug Fixes

* preserve exporter output and normalise client error handling ([#338](https://github.com/rknightion/sagemcom-f3896-py/issues/338)) ([499600e](https://github.com/rknightion/sagemcom-f3896-py/commit/499600e2764754f4c9e428dafb921c1fa405216a))


### Documentation

* keep project-specific checks and remove repeated instructions ([#276](https://github.com/rknightion/sagemcom-f3896-py/issues/276)) ([4522f36](https://github.com/rknightion/sagemcom-f3896-py/commit/4522f36b729a14cc5c04db2e9c5d3417a557ccad))
* optimise README and visuals for GitHub discoverability ([#310](https://github.com/rknightion/sagemcom-f3896-py/issues/310)) ([c11500a](https://github.com/rknightion/sagemcom-f3896-py/commit/c11500a4ce63bcb169b2e1534bfe731e474c1863))


### Build & CI

* refresh Alpine packages in the runtime image ([#343](https://github.com/rknightion/sagemcom-f3896-py/issues/343)) ([7544b86](https://github.com/rknightion/sagemcom-f3896-py/commit/7544b86b079dcb6171645e38928af04c6ec7b122))

## [0.8.1](https://github.com/rknightion/sagemcom-f3896-py/compare/v0.8.0...v0.8.1) (2026-12-10)


### Bug Fixes

* **ci:** reject stale uv lockfiles ([#192](https://github.com/rknightion/sagemcom-f3896-py/issues/192)) ([22520a8](https://github.com/rknightion/sagemcom-f3896-py/commit/22520a803d0644f447e5abd76c2090eb7fed3e5a))
* **image:** install patched alpine runtime packages ([#193](https://github.com/rknightion/sagemcom-f3896-py/issues/193)) ([eaee054](https://github.com/rknightion/sagemcom-f3896-py/commit/eaee0545117972b748ef79d72c2db58a872f0c4a))
* run checkout launchers with locked uv ([#214](https://github.com/rknightion/sagemcom-f3896-py/issues/214)) ([496d826](https://github.com/rknightion/sagemcom-f3896-py/commit/496d826259c11c3f271c612b2119f6c05a7aa1b2))
* **tests:** accept valid wide OFDM downstream channels ([#203](https://github.com/rknightion/sagemcom-f3896-py/issues/203)) ([0486f6f](https://github.com/rknightion/sagemcom-f3896-py/commit/0486f6ff0f848912a751175ee21531e476673f28))


### Build & CI

* drop ready_for_review workflow trigger ([#215](https://github.com/rknightion/sagemcom-f3896-py/issues/215)) ([11109b3](https://github.com/rknightion/sagemcom-f3896-py/commit/11109b3aaa5ed167aa2aafe8a379b3c9b65a2c23))
* require locked Python checks for the pilot ([#200](https://github.com/rknightion/sagemcom-f3896-py/issues/200)) ([8a19304](https://github.com/rknightion/sagemcom-f3896-py/commit/8a19304ae28fa1e697b94670f16f5d2b62b3aa1a))

## [0.8.0](https://github.com/rknightion/sagemcom-f3896-py/compare/v0.7.0...v0.8.0) (2026-11-30)


### Features

* mint release-please token from the OpenBao broker ([bc47690](https://github.com/rknightion/sagemcom-f3896-py/commit/bc4769082a88f2fce2a5cdbbeff974b69a765b1d))


### Bug Fixes

* **image:** remove unused pip and configure cursor reviews ([#100](https://github.com/rknightion/sagemcom-f3896-py/issues/100)) ([c8abdfe](https://github.com/rknightion/sagemcom-f3896-py/commit/c8abdfe08369b90c15cf4315e318474d6ad4306d))


### Documentation

* adopt canonical routing and bounded root rescue ([54cbcc0](https://github.com/rknightion/sagemcom-f3896-py/commit/54cbcc0bebb990bb098e3115d275de33ceb7e6f3))
* **agents:** drop stale history, cached facts and restated global rules ([cef85a0](https://github.com/rknightion/sagemcom-f3896-py/commit/cef85a0b250661d0dd568cfd58b119a161dd3c36))
* **agents:** review fix sagemcom-f3896-py AGENTS.md ([ea6d063](https://github.com/rknightion/sagemcom-f3896-py/commit/ea6d06343ee6c07b9cab0864846e79ebd57ee53b))
* **agents:** sagemcom-f3896-py to AGENTS.md standard ([d6d392d](https://github.com/rknightion/sagemcom-f3896-py/commit/d6d392d662f5475a46dae36702e13631ac4b68ad))
* align recovery contracts and compaction evidence ([9b271ba](https://github.com/rknightion/sagemcom-f3896-py/commit/9b271ba289415ad5290e6a5746e26cca36f4d846))
* **backlog:** sync fan-out protocol — CodeRabbit review gate ([0db8bdb](https://github.com/rknightion/sagemcom-f3896-py/commit/0db8bdb5f2d83419c6c4741252618efc4a9b0780))
* **backlog:** sync fan-out protocol — success criteria vs write authority ([fe3a244](https://github.com/rknightion/sagemcom-f3896-py/commit/fe3a24464442fb150dd9b8aa9d058b7e56e9cc9e))
* publish canonical agent documents ([c4fecaa](https://github.com/rknightion/sagemcom-f3896-py/commit/c4fecaa7cd9a69cdf7f71a0f50be8c2054ede3fd))
* publish canonical agent documents ([9bf1523](https://github.com/rknightion/sagemcom-f3896-py/commit/9bf15237abadfc7243c0f86e59fc4e3f1b6ac88c))
* publish canonical agent documents ([04435dd](https://github.com/rknightion/sagemcom-f3896-py/commit/04435dd9ea91c77f7390a783763086bbf60b765c))
* publish canonical agent documents ([c9d7446](https://github.com/rknightion/sagemcom-f3896-py/commit/c9d7446b54a3956e8abd721078d5d88e4b6d7959))
* publish canonical agent documents ([1a6e286](https://github.com/rknightion/sagemcom-f3896-py/commit/1a6e2868c053a97f23188d9a9422544e0a2e7c07))
* publish canonical agent documents ([0e5f24d](https://github.com/rknightion/sagemcom-f3896-py/commit/0e5f24db734943345e9615d0b84862c27cbb2b74))
* publish canonical agent documents ([e9354b1](https://github.com/rknightion/sagemcom-f3896-py/commit/e9354b191626b3846b6cd707dd51f247fcf61780))
* publish canonical agent documents ([45d4922](https://github.com/rknightion/sagemcom-f3896-py/commit/45d49223421ffd3ce2d329ec70682d82ea585971))
* publish canonical agent documents ([fec44f7](https://github.com/rknightion/sagemcom-f3896-py/commit/fec44f7e34c3ffbfb9cad2ca6a0c88974f25811d))
* publish canonical agent documents ([82104e9](https://github.com/rknightion/sagemcom-f3896-py/commit/82104e9699f44084089c1523c865b50590e6f2b3))
* publish canonical agent documents ([8542a22](https://github.com/rknightion/sagemcom-f3896-py/commit/8542a2268976b9b1280358b3b787c90e82026942))
* publish canonical agent documents ([8cbfbab](https://github.com/rknightion/sagemcom-f3896-py/commit/8cbfbab12bb3413617196115ecf149b154f57eec))
* publish canonical agent documents ([54bd0d3](https://github.com/rknightion/sagemcom-f3896-py/commit/54bd0d30135a2aa9b038e62da376d2c6b4837f6f))
* publish canonical agent documents ([6cee0d8](https://github.com/rknightion/sagemcom-f3896-py/commit/6cee0d8b9eef57afdf74bbcaf745948385bd7dbe))
* publish canonical agent documents ([6233470](https://github.com/rknightion/sagemcom-f3896-py/commit/62334707e12ac7d90ac8a52d53cbdc26a2ab4f6b))
* publish canonical agent documents ([6674ed9](https://github.com/rknightion/sagemcom-f3896-py/commit/6674ed96f8a8fdf57aee49f8d199cdb7deb027d9))
* publish canonical agent documents ([9c2d991](https://github.com/rknightion/sagemcom-f3896-py/commit/9c2d991b11d61311741cac484faf225b2f1857ee))
* publish canonical agent documents ([9c61b9a](https://github.com/rknightion/sagemcom-f3896-py/commit/9c61b9a20e2a40f5236f7d5bf377660f468fda99))
* publish canonical agent documents ([dc7c2b8](https://github.com/rknightion/sagemcom-f3896-py/commit/dc7c2b85939462afd54faff03d5bad37eed58cae))
* publish canonical agent documents ([dd334a4](https://github.com/rknightion/sagemcom-f3896-py/commit/dd334a44eb6af868b02b6defcb11e7af8bc3f7d8))
* publish canonical agent documents ([3cdcdbe](https://github.com/rknightion/sagemcom-f3896-py/commit/3cdcdbe4078bc27c3d52613893432891e7bf82e3))
* publish canonical agent documents ([56af1e9](https://github.com/rknightion/sagemcom-f3896-py/commit/56af1e9cb64bf8e6dbac7185bdf18f560a3bd179))
* publish canonical agent documents ([f5632ad](https://github.com/rknightion/sagemcom-f3896-py/commit/f5632ad1d343b6ea14ddd3d57423bcc4f268b2d7))
* publish canonical agent documents ([3af1a43](https://github.com/rknightion/sagemcom-f3896-py/commit/3af1a43811a168085f5c768061a1387d55bacb13))
* publish canonical agent documents ([20084e5](https://github.com/rknightion/sagemcom-f3896-py/commit/20084e570bca365d9b1c8cf990afbfe4e30bbc83))
* publish canonical agent documents ([d91b4d1](https://github.com/rknightion/sagemcom-f3896-py/commit/d91b4d191db840f97daf3c1b805c0e13f8275b05))
* publish canonical agent documents ([c2080af](https://github.com/rknightion/sagemcom-f3896-py/commit/c2080af6b7adef7281de08cd0a930dbf66290939))
* publish canonical agent documents ([d1e1c79](https://github.com/rknightion/sagemcom-f3896-py/commit/d1e1c79388bb638adaed729049faba891afe267a))
* publish canonical agent documents ([3b33b6f](https://github.com/rknightion/sagemcom-f3896-py/commit/3b33b6fcd03b1de1900b01891a33b0d98e106613))
* publish canonical agent documents ([1ae1ac7](https://github.com/rknightion/sagemcom-f3896-py/commit/1ae1ac7e07a93f1db3461a555dcd42d4761c02a2))
* publish canonical agent documents ([683baf2](https://github.com/rknightion/sagemcom-f3896-py/commit/683baf2591a4ca0dd5d3015be496a9472d358b6a))
* publish canonical agent documents ([56ac5bb](https://github.com/rknightion/sagemcom-f3896-py/commit/56ac5bbab3e4c5aa06777a32a5716c78171d35c3))
* publish canonical agent documents ([519db20](https://github.com/rknightion/sagemcom-f3896-py/commit/519db20de86f4a1ea36b6b35c08961ec9f7dbe6f))
* publish canonical agent documents ([0836eb1](https://github.com/rknightion/sagemcom-f3896-py/commit/0836eb1fcc1c7a8677fec2bc6f02062911026297))
* publish canonical agent documents ([ae3a3ba](https://github.com/rknightion/sagemcom-f3896-py/commit/ae3a3ba3e8897c58d32a1a8959e60abeda3b9e20))
* publish canonical agent documents ([4879da6](https://github.com/rknightion/sagemcom-f3896-py/commit/4879da69e972417576dff5fd5478bc1445203530))
* publish canonical agent documents ([f2717ea](https://github.com/rknightion/sagemcom-f3896-py/commit/f2717ea1dd13a912083f39c67cb6065d0aab93dc))
* publish canonical agent documents ([7340aff](https://github.com/rknightion/sagemcom-f3896-py/commit/7340aff64ca448762556159e564268f70b42f103))
* publish canonical agent documents ([dd9fa4a](https://github.com/rknightion/sagemcom-f3896-py/commit/dd9fa4ad5b5e9c92ed17e5d619cde4879d37cf85))
* publish canonical agent documents ([ea57db7](https://github.com/rknightion/sagemcom-f3896-py/commit/ea57db7a984f62b4f53cf2e13185902f3648fb5c))
* publish canonical agent documents ([8c2d7a3](https://github.com/rknightion/sagemcom-f3896-py/commit/8c2d7a3269e4f93b4f334ca3ddcd4107cad2bf10))
* publish canonical agent documents ([1e27d98](https://github.com/rknightion/sagemcom-f3896-py/commit/1e27d98c3de31b50be23bf6da00f568a021ac316))
* publish canonical agent documents ([b40038a](https://github.com/rknightion/sagemcom-f3896-py/commit/b40038ae9d3be7174be1d5a2411b5565bd6e6174))
* publish canonical agent documents ([7dcebe7](https://github.com/rknightion/sagemcom-f3896-py/commit/7dcebe714838ca5a8f2f9247519e70db64609de5))
* publish canonical agent documents ([cdb4b40](https://github.com/rknightion/sagemcom-f3896-py/commit/cdb4b40aa890709ddaab1978ba0f620f6754811d))
* re-import fan-out protocol (context-cost rules) ([4ee171f](https://github.com/rknightion/sagemcom-f3896-py/commit/4ee171f4c4827ac07a8a081a22a2605619e0c677))
* re-import the fan-out protocol at c1e6cb0 ([4cce394](https://github.com/rknightion/sagemcom-f3896-py/commit/4cce394dced03e20726d3e089528783f4f36e293))
* re-render the fan-out protocol from agent-docs ([a31d6a6](https://github.com/rknightion/sagemcom-f3896-py/commit/a31d6a6e3210a9d09fc7acc1a1b1d1e5ea94f8a2))
* re-render the fan-out protocol from agent-docs 711db6c ([d6fd289](https://github.com/rknightion/sagemcom-f3896-py/commit/d6fd2893266b1ec12ef09c72bcd61cdbd5cfe0f2))
* re-render the fan-out protocol from agent-docs b0d76d8 ([dc7e150](https://github.com/rknightion/sagemcom-f3896-py/commit/dc7e150a2510c2b818028b9b48dbe17c5dcd07bb))
* say where to report a problem in the README ([#86](https://github.com/rknightion/sagemcom-f3896-py/issues/86)) ([95787aa](https://github.com/rknightion/sagemcom-f3896-py/commit/95787aa6a8bb3ccefaa6cec6113cc08880badcb6))
* sync agent-docs, a wave's launch message is a file not a chat block ([afa35da](https://github.com/rknightion/sagemcom-f3896-py/commit/afa35dafdf58934f2d76a49c17dd0b13130a7ac2))
* sync approved fan-out scheduling and route verification ([d06a9c6](https://github.com/rknightion/sagemcom-f3896-py/commit/d06a9c659728d01d243df221ec8fa829aa586b0e))
* sync Astra routing and default wave reports to files ([79690b1](https://github.com/rknightion/sagemcom-f3896-py/commit/79690b1a233084082048c632a98ec2b2f55881c2))
* sync authorised Astra root judgement ([795de5b](https://github.com/rknightion/sagemcom-f3896-py/commit/795de5bfdf4a8072e58c91e9da9be8cecd9cfe55))
* sync authorised Astra root judgement ([cc18f6f](https://github.com/rknightion/sagemcom-f3896-py/commit/cc18f6f9c6d3ec5ac2d3a0242474739b3d4dec08))
* sync cost-aware fan-out routing and prompt guidance ([71a24cd](https://github.com/rknightion/sagemcom-f3896-py/commit/71a24cd68ad0ff53ad9f2a5201b45c7d1febc3d8))
* sync fan-out async decision-only guidance ([d49fb6f](https://github.com/rknightion/sagemcom-f3896-py/commit/d49fb6f5d58833d98a808be528ca2e84f1619d67))
* sync fan-out protocol from agent-docs ad7abd2 ([8cbfc07](https://github.com/rknightion/sagemcom-f3896-py/commit/8cbfc077d7a0cfea0beb2e6e49c345a1c21dae83))
* sync fan-out protocol, delegated root authority for unattended runs ([57fc72b](https://github.com/rknightion/sagemcom-f3896-py/commit/57fc72b106b46f8c3269ce7cc623c1ab5f63e8cd))
* sync fan-out protocol, explicit add does not bound the commit ([fc1c4f3](https://github.com/rknightion/sagemcom-f3896-py/commit/fc1c4f371e035c5d973c408f28683e774acb090e))
* sync fixed Astra low orchestration and rescue routing ([8574ca5](https://github.com/rknightion/sagemcom-f3896-py/commit/8574ca5e058856dd19bcf1f8b0a7be398ed54a8e))
* sync nineteen-worker Codex fan-out guidance ([c548dc2](https://github.com/rknightion/sagemcom-f3896-py/commit/c548dc23ec74e1e91661e96d7b5024c6480c1008))
* sync polling and integration contracts ([a19e85c](https://github.com/rknightion/sagemcom-f3896-py/commit/a19e85cad5403a48571cd5540326323b56db121a))
* sync root async question policy ([5d98b1c](https://github.com/rknightion/sagemcom-f3896-py/commit/5d98b1cdb2484683f2544f951964a8fee4f7c748))
* sync same-session fan-out recovery contract ([99444af](https://github.com/rknightion/sagemcom-f3896-py/commit/99444af9b2b22a2d4b6b7e0a2aade57fb55c9cc6))
* sync wave orchestration and existing-root contracts ([4808751](https://github.com/rknightion/sagemcom-f3896-py/commit/4808751c21637edcffdf545d2d849d9d44650579))
* sync wave reliability and worktree contracts ([04401b2](https://github.com/rknightion/sagemcom-f3896-py/commit/04401b2ca74cd10aaaf5bf3e5675760e4bf855b1))
* sync wave-root stage authority and lab-Mac GUI gate ([a1145aa](https://github.com/rknightion/sagemcom-f3896-py/commit/a1145aa372a487d39ee1d0c2153d01941ca9d6f6))
* **tracker:** align canonical fan-out protocol ([281613e](https://github.com/rknightion/sagemcom-f3896-py/commit/281613e45a9197c7f7cac1ccd17148d185acb79b))
* **tracker:** correct the canonical owner in the rendered header ([e4b0dd4](https://github.com/rknightion/sagemcom-f3896-py/commit/e4b0dd4175c69e423fe74fef978845a5475157aa))
* **tracker:** re-import the fan-out protocol from canonical ([0dffe2c](https://github.com/rknightion/sagemcom-f3896-py/commit/0dffe2c04aab26340cde849e508a2a2d6eb5c4f2))
* **tracker:** render agent documents from the canonical source ([05fd5cc](https://github.com/rknightion/sagemcom-f3896-py/commit/05fd5ccb5572a3bf0edf1a6c313768b5f02cf28e))


### Build & CI

* add auto-rc, arm-automerge and ghcr-cleanup ([d2f57e1](https://github.com/rknightion/sagemcom-f3896-py/commit/d2f57e1ac1d105ef454d76ab1ca547103a3d2339))
* align security workflows with the fleet standard ([f771293](https://github.com/rknightion/sagemcom-f3896-py/commit/f7712938c804a106eb499c976d20ba4807a93d10))
* **auto-rc:** only cut RCs for pushes from this repository ([f0c8e1e](https://github.com/rknightion/sagemcom-f3896-py/commit/f0c8e1ed27f6596bb74f75303fe6737a33cb3a0a))
* **auto-rc:** trigger on CI completion instead of push ([76cea0c](https://github.com/rknightion/sagemcom-f3896-py/commit/76cea0c87bc636da35a8b72d868f786ba6a87b52))
* bump the broker-token action pin ([91158e1](https://github.com/rknightion/sagemcom-f3896-py/commit/91158e147f02a9370ea062dffd90f1b9ef975319))
* clear the zizmor findings that fail fork pull requests ([32da9b5](https://github.com/rknightion/sagemcom-f3896-py/commit/32da9b5841863f87056f2d3cb7bddc90fc970fe6))
* move the runtime and minimum to python 3.15 ([#139](https://github.com/rknightion/sagemcom-f3896-py/issues/139)) ([97f56cb](https://github.com/rknightion/sagemcom-f3896-py/commit/97f56cbdc1f6ad4d18eb640dbf6957981729fd39))
* repin the release-automation reusables to v1.8.0 ([7d70a46](https://github.com/rknightion/sagemcom-f3896-py/commit/7d70a467fd4e741cea8fd196bdc159d7c9c3f7e5))
* repin the shared reusables to v1.18.1 ([fb8d0b8](https://github.com/rknightion/sagemcom-f3896-py/commit/fb8d0b801d7a1f8e7e522d87e117c9e0b213a624))
* run PR metadata checks in their own workflow so body edits do not restart CI ([#149](https://github.com/rknightion/sagemcom-f3896-py/issues/149)) ([a888703](https://github.com/rknightion/sagemcom-f3896-py/commit/a88870301d5afca3e5b8384010101ced88ff4acf))
* trim repeated CI work (fleet CI review) ([#163](https://github.com/rknightion/sagemcom-f3896-py/issues/163)) ([11e61dd](https://github.com/rknightion/sagemcom-f3896-py/commit/11e61ddcbf59afd610f4d3dcfb22ada362644893))
* validate branch updates through pull requests ([627886e](https://github.com/rknightion/sagemcom-f3896-py/commit/627886ece167fc3fe6c95ff0431353629b769bfb)), closes [#95](https://github.com/rknightion/sagemcom-f3896-py/issues/95)
* wire GitHub issue tracking (evidence, privacy sweep, backlog freeze, zizmor in ci-success) ([e6965a6](https://github.com/rknightion/sagemcom-f3896-py/commit/e6965a6fa3811aaffc7d8196cd8a7aae4eb68488))

## [0.7.0](https://github.com/rknightion/sagemcom-f3896-py/compare/v0.6.2...v0.7.0) (2026-07-03)


### Features

* add modem_registration, modem_software_update, modem_mode client methods ([2ce961d](https://github.com/rknightion/sagemcom-f3896-py/commit/2ce961d9a12748d52ea4d9adb5553ac2377dccd7))
* add RegistrationResult, SoftwareUpdateResult, ModemModeResult models ([28711a4](https://github.com/rknightion/sagemcom-f3896-py/commit/28711a41399e532d66f4f135fea87b78ca50457d))
* enrich modem_info with docsis_version, status, provisioning labels ([c68c451](https://github.com/rknightion/sagemcom-f3896-py/commit/c68c451e9d97f3fcdd4d17ea0adb2120872d5bb2))
* export registration, software update, and modem mode metrics ([7e13cd9](https://github.com/rknightion/sagemcom-f3896-py/commit/7e13cd985ba4ea9f92e6d6ae7a7c75195facbed5))
* export service flow metrics (max rate, burst, reserved rate, schedule type) ([915c93d](https://github.com/rknightion/sagemcom-f3896-py/commit/915c93d10a5edb56f501ad2e082bfac44105f4cc))


### Bug Fixes

* **deps:** update dependency prometheus-async to v26 ([#9](https://github.com/rknightion/sagemcom-f3896-py/issues/9)) ([409dae0](https://github.com/rknightion/sagemcom-f3896-py/commit/409dae08337983c647c61ef625cc8817b3010cd7))
* Dockerfile to reduce vulnerabilities ([dd057c6](https://github.com/rknightion/sagemcom-f3896-py/commit/dd057c6c2f5474838bcaf674fd858ced13012621))
* suppress prometheus_async SyntaxWarning on Python 3.14 ([afd7d2a](https://github.com/rknightion/sagemcom-f3896-py/commit/afd7d2acaa4947a956abcead4649b56b108d59a9))


### Documentation

* add design spec for additional Prometheus metrics ([6d3bc68](https://github.com/rknightion/sagemcom-f3896-py/commit/6d3bc681541832d959a11eac98ed3aaf33237b03))
* add implementation plan for additional Prometheus metrics ([fd715f3](https://github.com/rknightion/sagemcom-f3896-py/commit/fd715f34a05fadf40a1cfc849cf26432d7e695e4))


### Build & CI

* add hadolint + trivy Docker security scans ([7a0f5a0](https://github.com/rknightion/sagemcom-f3896-py/commit/7a0f5a038ee08a8ede2b757c8e38cc73bb6ba06f))
* add OpenSSF Scorecard via shared reusable workflow ([de2f982](https://github.com/rknightion/sagemcom-f3896-py/commit/de2f982b89c724e71d61b1e0319b376ab644d1d8))
* add Snyk -&gt; Snyk Cloud monitor (SCA/SAST/IaC/container) ([e0b7d55](https://github.com/rknightion/sagemcom-f3896-py/commit/e0b7d552d3028d88af1a09360b950c5ce7720029))
* adopt release-please; publish via shared container-publish reusable ([46236ae](https://github.com/rknightion/sagemcom-f3896-py/commit/46236ae8a7576c083962274987a6b1476e3c2f49))
* adopt shared rknightion/.github reusable security workflows ([10c636c](https://github.com/rknightion/sagemcom-f3896-py/commit/10c636ced5f3ee277ec67c2e90dec9a08322e971))
* auto-assign maintainer on new issues (notify by email) ([9954bc8](https://github.com/rknightion/sagemcom-f3896-py/commit/9954bc802ea98c38df2b8a6e7eeb4369313fc03f))
* bump shared rknightion reusables to v1.3.1 ([90c2058](https://github.com/rknightion/sagemcom-f3896-py/commit/90c2058f8c6d216da97f4f609d58dd7caf7157fe))
* drop CodeQL pull_request trigger to trim Actions fan-out ([7fb9ce7](https://github.com/rknightion/sagemcom-f3896-py/commit/7fb9ce7f9ae3c78ca45c1291b63474b2ea4d7ef5))
* fix Renovate automerge stall + add required ci-success gate ([01fad2b](https://github.com/rknightion/sagemcom-f3896-py/commit/01fad2bcb8a55df34e27dac98bbb966f0fd9e409))
* ignore E402 in exporter.py ([8d3ea2e](https://github.com/rknightion/sagemcom-f3896-py/commit/8d3ea2e5f2e68f25d90379f777f75a5a2f235248))
* migrate from Poetry to modern pyproject.toml ([e510dda](https://github.com/rknightion/sagemcom-f3896-py/commit/e510dda9214daa20a1b32701a5d6c71ef92ed38c))
* pin shared rknightion reusables to v1.0.0 ([55b047c](https://github.com/rknightion/sagemcom-f3896-py/commit/55b047ce981a89edf1ef5e0dcdec9174987e948a))
* reference rknightion/.github reusables [@main](https://github.com/main) (unpin from digest) ([1f23fd1](https://github.com/rknightion/sagemcom-f3896-py/commit/1f23fd14b208451d5e3874cf187528ff5cc6f3e3))
* remove notify-maintainer-on-new-issue workflow ([15dd6a8](https://github.com/rknightion/sagemcom-f3896-py/commit/15dd6a896342db0c7462f7b66385c2f8b6b2a5e9))
* resolve actionlint/shellcheck + zizmor workflow findings ([87e7a5e](https://github.com/rknightion/sagemcom-f3896-py/commit/87e7a5e2366e7dd1449a9b729f3de06c18cadda6))

## 2024-8-29 (v0.6.0)

  * Update dependencies
  * Document `MODEM_URL` option
  * Add `node_boot_time_seconds` metric calculated from uptime.
  * Add `modem_downstream_errors_total` that will replace
    `modem_downstream_errors` metric (clearer name).
  * **deprecated** the `modem_downstream_errors` metric. Will be removed on or after 1-7-2024.

## 2024-03-09 (v0.5.0)

  * Enable dependabot dependency management
  * Add `modem_upstream_timeout_count` metric that will replace
    `modem_upstream_timeouts` metric (clearer name).
  * **deprecated** `modem_upstream_timeouts` metric. Will be removed on or after 1-5-20204.

## 2024-02-17 (v0.4.1)

  * fix: `modem_upstream_ofdm` metric is now called `modem_upstream_ofdma`
  * fix: Return metrics when login fails (main cause: concurrent login)

## 2024-02-xx (v0.4.0)

  * 10 second timeout for fetching data
  * Keep previous metrics when a fetch fails (or times out).
  * Metrics duration now tracks fetching time, not web request delay.
  * Uses locking to prevent concurrent update requests

## 2024-02-09 (v0.3.1)

  * Container based on python 3.12
  * Parse more sample log messages
  * Updated dependencies

## 2023-12-30 (v0.3.0):

  * Fixed a bug where the metrics endpoint would break if the modem forgot
    about the session (for example: reboot while a session was active).
  * Updated pre-commit hooks
  * cli `logs` command prints all log entries (except for logins), not first 10.

## 2023-12-19 (v0.2.1)

  * Filter the "login success" messages by default.

## 2023-12-11 (v0.2.0)

  * Add a stable sort for event log items and use it in the web
    index page.
  * Build with Python 3.12
  * Update pre-commit settings
  * Log new modem log items with `f3896.eventlog` tag:
```
INFO:f3896.eventlog:2023-12-09T19:46:45+00:00 [notice]: US profile assignment change. US Chan ID: 27; Previous Profile: 10 13; New Profile: 11 13.;CM-MAC=44:05:de:ad:be:ef;CMTS-MAC=00:01:de:ad:be:ef;CM-QOS=1.1;CM-VER=3.1;
INFO:f3896.eventlog:2023-12-09T18:36:26+00:00 [notice]: US profile assignment change. US Chan ID: 27; Previous Profile: 9 13; New Profile: 10 13.;CM-MAC=44:05:de:ad:be:ef;CMTS-MAC=00:01:de:ad:be:ef;CM-QOS=1.1;CM-VER=3.1;
```
  * Log these messages in chronological order (newest last)

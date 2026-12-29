# Dependencies
Runtime: jsonschema 4.26.0 (MIT), jsonschema-specifications 2025.9.1 (MIT), referencing 0.37.0 (MIT), rpds-py 2026.12.2 (MIT), attrs 26.1.0 (MIT), typing_extensions 4.16.0 (PSF-2.0).
Dev: pytest 9.0.2 (MIT), pluggy 1.7.0 (MIT), iniconfig 2.3.1 (MIT), packaging 26.4 (Apache-2.0 OR BSD-2-Clause), Pygments 2.21.1 (BSD-2-Clause).
Build: setuptools (MIT). Only the direct dependencies are pinned; transitive versions are as installed when this was written.

## Model and serving runtime

- [Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) by the Qwen team is listed under Apache-2.0. The CPU demo uses the [qwen3:4b Ollama tag](https://ollama.com/library/qwen3:4b). The development machine reported model ID prefix 359d7dd4bcda. Verify the installed version when reproducing a run.
- [Ollama](https://github.com/ollama/ollama/blob/main/LICENSE) is distributed under the MIT license. Neither the server nor the model weights are redistributed here.

## Provenance

SignalTrace builds on the team's earlier integrated incident-agent and SignalTrace implementations. AI-assisted development was used for code, tests, packaging and documentation. Local Qwen inference is the runtime used by the CPU demonstration. The bundled fixtures are synthetic. No license for third-party material is changed by this package.

The design PDF embeds subsets of Inter (SIL Open Font License 1.1). See docs/Inter-OFL.txt. ReportLab was used to typeset the document and is not required at runtime.

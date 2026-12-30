[Smogon damage-calc](https://github.com/smogon/damage-calc/tree/1c8d037b818862259d3debbf4ac4ee363b9d8a7a/calc) MIT, see LICENSE.
The archive contains only compiled JS. Generation 0 dispatches to calculateChampions.
The registry 0.12.0 build lacks Regieleki in this generation and is intentionally unused.

The bridge directly invokes calculateChampions on cloned inputs, bypassing the browser-oriented index shim. The shim recurses with this TypeScript build. Only the move target is overridden for a single remaining target of a spread move. The battle stays in doubles. No upstream damage formulas are edited. Tests cover Transistor, Liquid Voice, Dragon Energy at partial HP, Mega stats and all four physical benchmarks.

Build inputs (not needed at runtime), extract under .work, excluding symlinks

- https://codeload.github.com/smogon/damage-calc/tar.gz/1c8d037b818862259d3debbf4ac4ee363b9d8a7a (SHA256 a6feef13ae3876f60ddca48da9499b248271bcd97e286f65991b96d0361eb07e), only calc/src is needed.
- https://registry.npmjs.org/typescript/-/typescript-5.9.3.tgz (sha512-jl1vZzPDinLr9eUt3J/t7V6FgNEw9QjvBPdysz9KfQDD41fQrC2Y4vKQdiaUpFT4bXlb1RHhLpp8wtm6M5TgSw==), extract package/lib/typescript.js under .work/ts.
- Run `node tools/build.cjs` then `python tools/pack.py` in a clean build directory at the repository root. Verify the zip hash in pokequant/engine.py (compression may differ across zlib versions).

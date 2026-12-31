# Third-Party Notices

BloodyPi incorporates designs, specifications, and toolchain components from the following projects:

## Pi (`earendil-works/pi`)

- **Repository:** https://github.com/earendil-works/pi
- **License:** MIT License
- **Copyright:** Copyright (c) 2026 Earendil Inc.

```text
MIT License

Copyright (c) 2026 Earendil Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Blood (`anomalyco/blood`)

The [Blood skill](.agents/skills/blood/SKILL.md) and its references come from [Blood v0.0.26](https://github.com/anomalyco/blood/tree/v0.0.26/skills/blood) under the [MIT license](.agents/skills/blood/LICENSE).

- **Repository:** https://github.com/anomalyco/blood
- **Role:** Compiler, `std` library, and workspace packages (`http`, `lua`, and related toolchain dependencies) used to build and run BloodyPi.

## ICU word dictionaries

The TUI embeds the Chinese/Japanese, Thai, Lao, Khmer and Burmese word dictionaries from [ICU 76.1](https://github.com/unicode-org/icu/tree/release-76-1/icu4c/source/data/brkitr/dictionaries). The [Unicode license and dictionary notices](packages/tui/ICU-LICENSE.txt) apply to these data files and their embedded copies.

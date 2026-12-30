# GraphFables

Functions, graphs, shifts, inverses, exponentials and logs, one puzzle a day. GraphFables is a daily precalculus puzzle built around the mistakes everyone makes: shifting the wrong way, taking 1/f for the inverse, adding where exponents multiply, keeping a root that doesn't belong. Each puzzle has four choices; one is right, and each of the other three is exactly what a named mistake produces. It is part of the Math Fables shelf, and is built on [FablesCore](https://github.com/Collegeville/FablesCore).

> **Spoiler notice:** the puzzles and their answers are open content, and you're welcome to browse them. Reading ahead will spoil your own fun, so play first: [play GraphFables](https://collegeville.github.io/GraphFables/).

## Concepts

| Concept | Common mistakes |
| --- | --- |
| Shifts and reflections (`transformations`) | Shifting the way the sign inside says; a change inside read as vertical; stretching instead of squeezing; the order of stretch and shift; reflecting across the wrong axis |
| Functions (`functions`) | Leaving 0 out of a square root's domain; a zero on top treated as a problem; f⁻¹ taken as 1/f; composing in the wrong order; squaring a negative input without brackets |
| Exponentials (`exponentials`) | Adding instead of multiplying for repeated growth; simple instead of compound percent; multiplying exponents that should add |
| Logarithms (`logarithms`) | The product, quotient and power rules turned around; swapping base and power; keeping a root that makes a log undefined |
| Polynomials (`polynomials`) | Root signs; end behavior from the wrong term; touching versus crossing; building a polynomial from its roots |
| Rates of change (`rates`) | Forgetting to divide by the change in x; ignoring the starting point; subtracting exponents |
| Mixed (Sunday capstones) | Several of these at once |

Every puzzle ends with a one-line moral. Players get two tries. Puzzles use real numbers unless they say otherwise, and √ always means the principal (non-negative) root; Help says so.

## Preview

In GitHub Desktop, choose **Repository > Show in Finder** and double-click `index.html`. Add `?date=2026-12-10` to the end of the address to play another day; the bank covers 2026-12-10 through 2027-03-07. To read every puzzle with its answer and explanation, double-click `review.html` instead.

## How the puzzles are made and checked

Nothing is typed as an answer: everything is computed, and computed twice.

- **Templates.** Puzzles come from the templates in `tools/templates.py`: 32 across the six concepts at levels 1 to 3, and 5 Sunday capstones. Each draws a few values from a seeded random stream, works out the right answer by the usual rule, and works out each wrong choice by applying its named mistake. The templates write every label and explanation in plain Unicode; nothing shown to the player is printed by sympy.
- **The checker.** `tools/check.py` works out every right answer again with [sympy](https://www.sympy.org) from the drawn values alone: a shift by testing which shifted copy of the base graph matches, a domain with `continuous_domain`, an inverse with `solve`, a turning point from the derivative, end behavior from limits, a log equation with its domain checked. It rejects a draw, and draws new values, if the template's answer disagrees, if a wrong choice is secretly right, or if two choices are equal in words or in value. It reuses the `same()` comparison from the Math Fables drafts, which handles expressions, sets, intervals, points, numbers and text. The build prints how many draws each check rejected.
- **The builder.** `node tools/build-bank.js` (or ask Claude to) plans the weeks, sends every slot to the checker in one batch over stdin, and writes `puzzles/bank.js`. Python 3 with sympy 1.14.0 is needed.
- **Weeks.** Each week takes two templates from each of levels 1, 2 and 3, spread over the concepts, and climbs from Monday to Saturday by difficulty; Sunday is a capstone that mixes several ideas. In the daily track a template returns only after four weeks, with new values, and no two puzzles anywhere in the bank are alike.
- **Difficulty** is scored from the template's level, its reasoning steps and the length of the prompt.
- **The bank** has thirteen weeks of daily puzzles, less the three days before launch (88, from Thursday 2026-12-10 through 2027-03-07) and 101 Unlimited puzzles: three from each template and one from each capstone, across every concept and three levels. `test/fixtures/bank-v1.json` pins the first edition: later editions append weeks and Unlimited puzzles and never change a published puzzle, its ID or its number. The three puzzles laid out for the days before launch are held for 2027-03-23, 2027-03-24 and 2027-04-05, which makes 91 daily puzzles in the file. **Every day is filled only through 2027-03-07**; after that, FablesCore replays the collection on days without a new puzzle, until more weeks are added.

To add puzzles: add templates, append a new block of weeks and Unlimited slots after the last ones (as CodeFables' editions do), rebuild, and pin the old bank in a new fixture.

## Publishing

`.github/workflows/publish.yml` runs just after midnight US Central every day, on every push to `main`, and on demand. It installs sympy, runs the tests, builds `dist/` with `tools/build-site.js`, and deploys to GitHub Pages. Only daily puzzles through today are published, so tomorrow's answers cannot be read from the site.

## One-time settings

On the GitHub website, in this repo:

1. **Settings > Pages > Source:** choose **GitHub Actions**.
2. **Settings > Actions > General > Workflow permissions:** tick **Allow GitHub Actions to create and approve pull requests**, so the FablesCore update workflow can open pull requests.

## FablesCore

The `fables-core` folder is a copy of FablesCore (see `fables-core/VERSION`). The **Update FablesCore** workflow checks weekly for a newer release and opens a pull request with it.

## Decisions

- sympy is pinned (1.14.0) in the publish workflow, so the checker behaves the same in CI as on the Mac. Because labels never come from sympy's printing, a sympy upgrade can't change a published puzzle.
- No complex numbers, as the Math Fables conventions ask.
- No figures yet: the transformation puzzles would give their answer away in a picture. A figure can be added later for puzzles where it doesn't.
- Two tries per puzzle.
- The color is a deep royal blue (#1e3a8a), darker than CodeFables' blue and more saturated than ResearchFables' navy.

## Tests

`npm test` (Node 20 or later, python3 and sympy). It rebuilds the bank, so every answer is checked again, and checks it matches the committed file; checks the bank against the core's rules; checks that every explanation names the mistake behind each wrong choice, that templates don't repeat within four weeks, and that the first edition is unchanged; plants errors to show the checker catches them; and checks the published-site build.

## License

Code is under the [MIT License](LICENSE). Documents, written content, images, audio, and video are under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); see [LICENSE-CONTENT](LICENSE-CONTENT). © 2026 Michael A. Heroux.

## Image policy

No photos or likenesses of any real person, living or dead, appear in this repo or on anything built from it. All images are created together with Claude, so Michael A. Heroux owns them and they are licensed CC BY 4.0. The only exception is Michael himself: his standard professional portrait and an occasional informal photo. Any other exception needs Michael's explicit approval for that specific case. Future contributors, including AI coding sessions, must follow this policy.

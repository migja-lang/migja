# Keyword probabilities (P0-3b)

Model: `unsloth/Qwen3-8B-unsloth-bnb-4bit` (base, no Migja training, no grammar in context). Score = mean over snippets of
log P(candidate + following character | prefix); higher is more expected. `Δ` is the gap to the best.

## `fold`

| Candidate | Mean log-prob | Δ | Approx. prob | Tokens in position |
| :--- | ---: | ---: | ---: | ---: |
| `acc` | -7.27 | 0.00 | 0.1% | 1 |
| `reduce` | -7.80 | -0.53 | 0.0% | 2 |
| `fold` | -9.01 | -1.74 | 0.0% | 2 |
| `sum` | -9.47 | -2.20 | 0.0% | 1 |

## `some`

| Candidate | Mean log-prob | Δ | Approx. prob | Tokens in position |
| :--- | ---: | ---: | ---: | ---: |
| `some` | -11.66 | 0.00 | 0.0% | 2 |
| `val` | -13.09 | -1.43 | 0.0% | 1 |
| `has` | -15.56 | -3.90 | 0.0% | 1 |
| `just` | -16.54 | -4.88 | 0.0% | 2 |

## `none (pattern)`

| Candidate | Mean log-prob | Δ | Approx. prob | Tokens in position |
| :--- | ---: | ---: | ---: | ---: |
| `nil` | -8.62 | 0.00 | 0.0% | 1 |
| `null` | -9.97 | -1.35 | 0.0% | 1 |
| `none` | -11.38 | -2.76 | 0.0% | 2 |
| `nothing` | -12.17 | -3.55 | 0.0% | 2 |

## `none (value/type)`

| Candidate | Mean log-prob | Δ | Approx. prob | Tokens in position |
| :--- | ---: | ---: | ---: | ---: |
| `nil` | -14.87 | 0.00 | 0.0% | 1 |
| `none` | -17.26 | -2.39 | 0.0% | 1 |
| `void` | -17.38 | -2.52 | 0.0% | 1 |
| `null` | -18.83 | -3.96 | 0.0% | 1 |

## `pure`

| Candidate | Mean log-prob | Δ | Approx. prob | Tokens in position |
| :--- | ---: | ---: | ---: | ---: |
| `const` | -15.27 | 0.00 | 0.0% | 1 |
| `pure` | -16.12 | -0.85 | 0.0% | 1 |
| `safe` | -18.35 | -3.08 | 0.0% | 1 |
| `clean` | -18.40 | -3.13 | 0.0% | 1 |

## `bold`

| Candidate | Mean log-prob | Δ | Approx. prob | Tokens in position |
| :--- | ---: | ---: | ---: | ---: |
| `bold` | -7.36 | 0.00 | 0.1% | 1 |
| `b` | -11.88 | -4.52 | 0.0% | 1 |
| `strong` | -14.34 | -6.99 | 0.0% | 1 |
| `heavy` | -16.27 | -8.92 | 0.0% | 1 |

## `muted`

| Candidate | Mean log-prob | Δ | Approx. prob | Tokens in position |
| :--- | ---: | ---: | ---: | ---: |
| `small` | -10.35 | 0.00 | 0.0% | 1 |
| `gray` | -11.42 | -1.07 | 0.0% | 1 |
| `dim` | -12.35 | -2.00 | 0.0% | 1 |
| `muted` | -13.55 | -3.20 | 0.0% | 1 |
| `faint` | -15.47 | -5.12 | 0.0% | 1 |

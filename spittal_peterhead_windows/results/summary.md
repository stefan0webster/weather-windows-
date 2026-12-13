# Results summary

Hindcast: ERA5 1995-2024, hourly, 3 points along the route.
Campaign: 31 steps, 17.8 days of work with no weather delay.
Lay leg operational limit: Hs <= 1.77 m (design x alpha).

## Campaign duration by start month (days)

|     |   n |   p50 |   p90 |   mean |
|:----|----:|------:|------:|-------:|
| Jan |  30 |  96.4 | 118   |   93.6 |
| Feb |  30 |  73   | 100.2 |   75.1 |
| Mar |  30 |  59.1 |  77.9 |   57.9 |
| Apr |  30 |  40.1 |  49.1 |   39.8 |
| May |  30 |  29.3 |  38   |   30.3 |
| Jun |  30 |  26.3 |  37.5 |   27.5 |
| Jul |  30 |  24.4 |  31.9 |   24.8 |
| Aug |  30 |  23.7 |  34.6 |   29   |
| Sep |  30 |  52.7 | 107.4 |   61   |
| Oct |  30 |  99.2 | 161.9 |  103   |
| Nov |  30 | 107.6 | 165.5 |  111   |
| Dec |  29 | 107.8 | 138.1 |  104.5 |

Best start month (lowest P90): **Jul**, P50 24 d, P90 32 d.
Worst start month (highest P90): **Nov**, P50 108 d, P90 165 d.

## Does the best start month survive the sensitivity tests?

|                                    |   no-weather days | best start (P90)   | worst start (P90)   |
|:-----------------------------------|------------------:|:-------------------|:--------------------|
| Base case                          |           17.8333 | Jul                | Nov                 |
| No alpha factor (perfect forecast) |           17.8333 | Jul                | Jan                 |
| Lay design Hs 2.0 m                |           17.8333 | Jul                | Oct                 |
| Lay design Hs 3.0 m                |           17.8333 | Jul                | Nov                 |
| Joint design Hs 2.0 m              |           17.8333 | Jul                | Oct                 |
| Pull-in design Hs 1.5 m            |           17.8333 | Jul                | Oct                 |
| Pull-in design Hs 2.5 m            |           17.8333 | Jul                | Nov                 |
| Lay rate 0.25 km/h                 |           31.6667 | Jul                | Oct                 |
| Lay rate 1.0 km/h                  |           10.9167 | Jul                | Oct                 |
| No offshore joint                  |           15.8333 | Jul                | Oct                 |

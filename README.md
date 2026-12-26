# Warehouse Walk Saver

> **Can pickers walk less without moving a shelf?** Yes, 31% less on 2,548 real cart runs.

**Warehouse pickers can walk 31% less without moving a single shelf.** This tool reads a day's pick lists and a shelf map, puts orders that sit near each other on the same cart, and writes each list in the shortest walking order.

**[Push a cart through the 3D warehouse](https://harshpaswanpro.github.io/warehouse-walk-saver/)**

![Tour of the 3D warehouse](assets/tour.gif)

It matters to the people doing the work: in a Zebra Technologies survey, nearly eight in ten warehouse workers said [walking fewer miles a day](https://www.zebra.com/us/en/about-zebra/newsroom/press-releases/2022/eight-in-10-warehouse-associates-say-positive-workplace-changes-are-happening-amid-labor-shortage.html) would make the job more enjoyable.

## What it found

I replayed 2,548 real cart runs from a shoe warehouse, over 49 days from August to October 2023.

| Idea | Effect on walking |
|---|---|
| Write each list in the best walking order | 15% less |
| Best order, and nearby orders on one cart | **31% less** (29% to 33%) |
| Move the best-sellers to the front | **9% more** than leaving them |

![Walking distance for each idea](assets/ideas.png)

The last row is the surprise. Moving best-sellers to the front is the usual advice, and it did bring the busy shelves 13% closer. But shoes that were picked together no longer stood together, so each cart had to enter 5.1 aisles instead of 4.7. That cost more than it saved.

Grouping barely delays anyone. With 20 carts planned at once, 9 in 10 carts wait 2 minutes or less for the orders they are grouped with.

![Walking saved on each test day](assets/days.png)

## Use it

```
pip install -e .
walksaver plan 2023-10-18 --out cart_lists.csv   # new cart lists for one day
walksaver report                                 # Excel pack, charts and the page
walksaver study                                  # replay all test days, about a minute
```

For your own warehouse, give `plan` two files and set the aisles in `config.yml`:

| File | Columns |
|---|---|
| `--picks` | cart, planned_at, order, item, shelf, pairs |
| `--shelves` | shelf, x, y, level |

`reports/shift_pack.xlsx` has a savings calculator, ready-made cart lists with a scan column, and the result for each day.

## How it works

1. **Floor.** Shelves open onto aisles, and three corridors join the aisles. Distance follows those lines, never through a rack.
2. **Route.** Start with the nearest shelf, then keep reversing and moving pieces of the trip while it gets shorter. On 200 real carts it matched the true shortest walk 195 times, and was 0.1% longer overall.
3. **Grouping.** Join the two loads that save the most walking, repeat while they fit on a 24-pair cart. An order's share of a cart is never split. If the result is not shorter, the original carts stay.
4. **Fair test.** Shelf moves were chosen from January to July only. All results are from later days.

## What it cannot tell you

- **Where carts start.** The data does not say. From four possible places the saving was 29% to 36%, and moving best-sellers was worse every time.
- **What pickers really walked.** "As written" means following the pick list line by line.
- **Time.** Lifting, scanning and queues are not in the data, so savings are distance only. The hours in the Excel pack use example inputs you should change.
- **The whole floor.** 11% of picks are in areas missing from the map. They count towards cart space, not distance.
- **Distance in metres.** The published file calls its units metres, which would make the building about 1.4 km long. I report percentages only.

## Data

Rodrigo Furlan de Assis, *Order Picking Dataset from a Warehouse of a Footwear Manufacturing Company*, Mendeley Data, V1, 2024, [doi:10.17632/pf2w725pw3.1](https://doi.org/10.17632/pf2w725pw3.1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The author anonymised it and randomised parts. See [data/README.md](data/README.md) for what I changed.

## Project map

| Path | What is there |
|---|---|
| `src/walksaver` | the floor, routes, grouping, study, planner and page |
| `tests` | 20 tests, run on every push |
| `config.yml` | aisles, start point, cart size, group size |
| `docs/index.html` | the 3D page, one file, no libraries |

Built with AI assistance. Code is under the MIT licence.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.

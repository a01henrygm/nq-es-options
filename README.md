# NQ / ES options analytics (local, Windows and Mac)

A personal options-analytics dashboard that runs on your own PC. A Python backend downloads options data from
Cboe's free delayed quotes (or from Massive, formerly Polygon.io, if you switch), calculates exposure levels, stores history in SQLite, and serves a browser dashboard.

## Quick start (Windows)

1. Install Python 3.12 or 3.13 (3.11 to 3.14 also work; a brand-new release may lack ready-made packages) from https://www.python.org/downloads/ and tick **Add python.exe to PATH** on the first
   installer screen. (The Microsoft Store shortcut named `python` that comes with Windows is not a real Python. Downloading the installer is
   not enough; you must run it to the end.)
2. **Extract** the zip (right-click it, **Extract All...**). Do not double-click files while still inside the zip; Windows
   would copy only that one file and the setup would fail. Put the extracted folder anywhere, for example `C:\nq-es-options`.
3. Double-click **diagnose.bat**. It sets itself up on the first run, downloads Cboe's files, and tells you in plain
   English what they contain (underlying price, timestamp, which fields are filled). It saves a sample to
   `logs\diagnose_sample.json`.
4. Double-click **start.bat**. The dashboard opens at http://127.0.0.1:8000 and refreshes by itself every 2 minutes.

No account and no API key are needed for the default data source (Cboe delayed quotes). Stop with Ctrl+C in the
window, or run **stop.bat**. Run the tests with **run_tests.bat**. Logs: `logs\app.log`.

### Using both Cboe and your Massive/Polygon key

Both sources can run at the same time, and the dashboard has a **Data source** dropdown (top left) to switch between them.
Each source keeps its own data and history, so nothing is mixed. Your choice is remembered.

1. Open `.env` in Notepad. Paste your key after `MASSIVE_API_KEY=` and save. Never paste the key into a chat or email.
2. Double-click **diagnose.bat**. For your key it reports whether the key is accepted, whether the options chain is on your
   plan, and whether trades and quotes are available (a true net drift needs both).
3. Close any open start.bat window and run **start.bat** again. Massive appears in the dropdown once a key is present;
   until then it shows as "not set up".

Symbols differ by source: Cboe uses `_NDX` and `_SPX`; Massive uses `QQQ` and `SPY` (or `I:NDX` and `I:SPX` if your plan covers
index options). Set them with `CBOE_UNDERLYINGS` and `MASSIVE_UNDERLYINGS` in `.env`. Futures prices and the basis you type
on the Levels tab are shared by both sources.

## New in 1.60.1

- Globe: real full screen on computers (Esc leaves it), with views, places and layers on top of the globe. On an iPhone it fills the app.

## New in 1.60.0

- Globe: one-tap views (Overview, Ships, Energy, Military, Markets, Nature), a quieter start, and a FULL button. On a phone, details and layers open as sheets over the screen, and the controls are bigger.
- Taken out because they were weeks late: US carriers (weekly report) and the strait, canal and port counts. The strait table now counts ships heard there right now.

## New in 1.59.1

- Globe: disaster alerts come from GDACS's public feed, place names in world events read cleanly, US ship positions always use the newest weekly report, and war stories pinned to Washington or the UN no longer make a conflict zone.

## New in 1.59.0

- **Globe, 48 layers in seven groups**: energy (pipelines, refineries, terminals, LNG, offshore, strategic reserves, nuclear and power plants), trade (ports, port activity, canals, lanes, freight routes, land corridors),
  military (bases, US carriers, attacks on ships, missile and drone reports, exercises, borders, conflict zones, US airspace limits), markets (exchanges, central banks, financial centers, commodity hubs, gold, critical
  minerals), environment (wildfires, storms, floods, volcanoes, tsunami messages, extreme weather, earthquakes) and ten straits and canals. Each layer has its own icon, color and switch.
- State and province borders, their names and 7,300 cities appear as you zoom in. Markers that would overlap become one with a number.
- Filters by region, time and subject work on the globe and the event feed together. Aircraft have trails like ships do.
- Everything is marked LIVE, DELAYED, REPORTED, COMPUTED, REFERENCE or HISTORY, with its source and time. Nothing is simulated.
- Pipelines, LNG terminals, nuclear plants (Global Energy Monitor) and ports (IMF PortWatch) are made into one small file by GitHub with each site build (`phone/globe_job.py`); both apps download it.
- Fixed places are in `frontend/vendor/globe-ref.json` and `globe-detail.json`, built by `globe/build_ref.py` from `globe/data/reference.psv` and open data.
- Not covered by any free source: airspace limits outside the US, exact warship positions, and ships where no free receiver listens.

## New in 1.58.0

- **Globe** (Maps, code GLOB). A 3D globe with news pinned where the headline says it is happening, oil and gas tankers, cargo ships, military aircraft, earthquakes, oil terminals, oil and gold
  prices, and how many tankers pass each strait. Tap anything for its details; tap a story to fly there. LIVE shows the last reported positions, REPLAY 24H runs the last day in 40 seconds.
- Ships around Hormuz come from hormuz.data-tracking.net every 30 minutes, and from hormuz.now every minute when its answer can be read. The Red Sea is every 30 minutes, the Baltic every minute, ten more
  areas (Singapore, Gibraltar, the Channel, Denmark, Bosporus, Suez, Houston, New York, Los Angeles, Panama) every 3 minutes where Open Waters has a receiver.
- Nothing is estimated: ships and planes only glide between two positions that were received, and every feed shows the time it last answered, or why it did not.
- All feeds are free and need no key. They download only while the tab is open; with it closed, the computer app asks for ships every 30 minutes so a replay has something to show.
- The 3D part is `globe/qglobe.js`, built into `frontend/vendor/qglobe.js`.

## New in 1.57.0

- **Vol surface: put side and call side.** A new part above the surface sets the put below price beside the call the same distance above it, per expiry, and says which side has more
  vol, at what price (in NQ or ES points) and by how much. The lead is judged one standard deviation out; under 1 IV point apart counts as even. The chart shows both sides for one expiry.
  The 3D view and the heatmap mark the price and name the put and call side, and **Side** shows one of them alone with the colors unchanged.

## New in 1.56.0

- **Level drift: market type.** The background is colored by a hidden Markov model on NQ's 5-minute candles, 8:00 AM to 4:00 PM ET: blue quiet, purple trending, red expanding, with an off
  switch. It learns from up to 8 earlier sessions (it needs 3), judges candle size against what that half hour usually has, and reads each candle with only what was known when it closed,
  so past colors never change. A change needs two candles in a row. Checked on micro NQ minutes, 765 sessions from Nov 2022 to Nov 2025: in the half hour after red, candles averaged 1.36 times
  their usual size (0.9 after blue and purple). After purple, price kept its direction 51% of the time, so it is not a direction signal.

## New in 1.55.0

- **Level drift: boxes with arrows**, next to flowing zones and lines in the Levels menu. A box stays put until the level has been about 14 NQ points (0.05%) away for 10 minutes. Then a
  new box starts where the shift began, with an arrow and the points moved. So a shift under way shows as a new box up to 10 minutes later; the name at the right is always the level now.

## New in 1.54.0

- **Level drift: real NQ candles.** Price is NQ as traded, in 1, 3, 5, 15 or 30 minute candles, from Yahoo's chart of NQ=F (about ten minutes late). It works with Cboe and Alpaca,
  and the line is still there under Price. The minutes are kept for 120 days, so past days have their candles too. On this tab the levels move to NQ by what NQ and the index
  actually traded at in the same minutes, not by a typed basis. SPX has no candles.
- **Level drift: flowing zones.** Every level is a band whose edges glide as it moves (Levels can go back to lines). One-reading spikes are smoothed out of the band, and it always
  ends where the level is now. Bands are 0.06% to 0.18% of price tall; walls, flips and other single prices get the smallest one.
- **Stack map, Session (the first two charts) and Interval map** use the same NQ candles in place of the price line, with their levels in NQ points.
- **Levels at the right time:** Session, Interval map, 0DTE GEX and Replay drew levels at the time they were calculated, about 15 minutes to the right of price. They
  now sit at the time of the options data, on stored days too.
- **Moving charts:** drag moves the chart and the wheel zooms, on every chart. The zoom box is gone, and on a computer you no longer tap a chart first (on a phone you
  still do, so a finger can scroll past it). On Level drift the names at the right follow as you move.

## New in 1.53.0

- **Level drift** (Maps, code DRFT). Every kind of level is its own line that moves through the day, with price as a plain line: GEX, walls, flips, charm, vanna, DEX, volume,
  open interest, expected move, IV walls, new positions, stack zones, HOD / LOD, quant targets, VIX day and Game plan, each with its own on / off button. Play runs the day from the
  start, and a table shows how far each level moved and whether price is closing in on it. Levels and price are both drawn at the time of the options data and stop together.
  GEX, DEX, charm, vanna, volume and open interest follow the size-weighted center of the zone, so a line can sit between strikes. Days already stored work too. Levels
  that follow price or the clock (HOD / LOD, quant targets, the 1 and 2 SD moves) keep their path from this version on.

## New in 1.52.0

- **Vol surface: Confluence today.** The top of the Vol surface tab lists today's stacked areas that the surface agrees with (IV spikes, vega walls, the skew
  flip, and 1 / 2 SD edges priced with the skew), in NQ / ES points, and says what the surface's shape prices for the day. Not backtested.

## New in 1.51.0

- **Alpaca on the computer.** The iPhone app's free data source is now in the Mac and Windows app too, next to Cboe. Paste your Alpaca Paper trading keys on
  the **Data status** tab, then pick Alpaca under Settings, Data source. QQQ and SPX options, close to exact, no NDX. NQ is the traded price from Yahoo (about ten
  minutes late), measured against QQQ, as on the phone. Cboe stays the default and each source keeps its own history.
- **Futures contracts roll by themselves.** When the contract in the settings has expired, the app moves to the one trading now (NQH27 and ESH27 today). A price
  or basis you typed before the old one expired is no longer used: save a new one, or the fair value from the option chain is used.

## New in 1.50.1

- **Vol surface** is one smooth sheet with no holes. Prices and dates without a quote are filled in from the quotes around them, and tapping a point says so.
  Drawing only: no level uses the filled parts.
- **Early closes:** options that expire on a 1:00 PM close now count down to 1:00 PM everywhere (implied volatility, greeks, expected move, charm, the session cone), not 4:00 PM.

## New in 1.50.0

- **The plan locks before the open.** The first time the Day sheet or Daily report is opened with fresh data after 8:35 AM ET, the side, both lines, the levels to watch,
  the high and low and the setups are locked and stay the same all day. The one update is at 9:30, when the high and low move to the real open. Before 8:35 it says Draft.
  The Pre-market sheet locks the same way between 8:35 and 9:30.
- **Early closes:** the Monte Carlo, projected HOD / LOD and Game plan now count the time left to 1:00 PM on those days, not 4:00 PM.

## New in 1.49.1

- **Daily report opens on the iPhone after 9:30 again.** iPhones write times differently from Chrome, and the parts that start at the open could not read them.
- **Monte Carlo HOD / LOD** draws a new set of simulated paths every day. It used the same set every day before. Within one day the set stays the same, so the
  levels move only with price, volatility and the time left.

## New in 1.49.0

- **Daily report** now holds every report in the app, sorted into sections, each with a picture or table and what it means: the plan, levels and playbook,
  dealers (GEX, 0DTE, delta, charm, vanna, flip), open interest and volume, volatility, today so far, odds and setups, companies and calendar, and how it has
  done. Anything without data is listed on the last page. **Update now** makes a fresh one.

## New in 1.48.0

- **Daily report** tab: the Day sheet as one PDF. The iPhone opens the share sheet (Save to Files); the computer saves it in Downloads. The flag of Israel
  is at the top of the PDF, with room beside it for a photo you choose; the photo stays on the device.

## New in 1.47.0

- **Company reports by themselves.** `phone/companies_job.py` reads QQQ's ten biggest companies from their SEC filings twice every weekday (GitHub, `phone.yml`)
  and publishes `companies.json`; both apps download it. Each report shows the date and time it came out. Numbers follow the 10-Q or 10-K, which can come
  days after the press release; until then the sheet says a new report is out.
- **Dates and times everywhere** in place of status words. Data too old for the situation still says Old, with its time.

## New in 1.46.0

- **Day sheet**, next to the Pre-market sheet: one page in black and white pictures, in NQ prices. Bull or bear (four votes), the two prices that change it, the high and low of
  the day at 80, 90, 95 and 100% of past days, the best Game plan setup with risk and reward in points, and the levels to watch at the New York open.
  Also the market regime (trend by calm, normal or wild) and the last reports of QQQ's ten biggest companies. The side and lines lock at 9:30 and each call is scored against the real day. Early closes are allowed for. Rules: `backend/services/day_sheet.py`.
- **Real overnight NQ levels on the iPhone app:** overnight, Asia, London, midnight, 8:30 and yesterday's regular session, from NQ's own 5-minute trades.
  The computer app has no feed for these yet, so its sheet uses the option levels.

## New in 1.45.0

- **iPhone app that works with the computer off.** Open https://a01henrygm.github.io/nq-es-options/ in Safari, tap Share, then Add to
  Home Screen. The app runs Q DATA's own engine on the iPhone (`phone/`, `backend/phone_engine.py`) and pulls free options data from
  Alpaca. It needs an Alpaca account (email only) and its Paper trading API keys, typed into the app once and kept on the iPhone.
  - **Data:** QQQ and SPX options from Alpaca's free indicative feed: close to the real quotes, not exact; trades are 15 minutes late.
    There is no NDX. SPX's price is worked out from its options. QQQ levels become NQ prices by what the
    two really traded at in the same minutes: NQ is the futures quote itself (Yahoo's NQ=F, about ten minutes late, through a free relay).
  - **Prices are complete even if the app was closed:** opening it loads every minute of the last five sessions (the newest 15 minutes come from
    the app's own live price). How the option levels moved is only stored while it is open. Separate from the computer's.
  - Empty on the iPhone: Volatility index, Earnings and Chart read.
- **Phone layout.** The six groups are a tab bar at the bottom on touch screens. The computer app keeps its layout and its Cboe data.
- The TradingView indicators did not change: nothing to re-add.
- **GARCH expected move.** The EM +/- 1, 2, 3 SD levels in the Q DATA Pro copy now come from a GARCH(1,1) forecast on about three years of
  sessions: fixed for the day. The same table is on the Expected move page. Without that history the options' own move is used, as before.
- **Slimmer zones.** No zone in the Q DATA Pro copy or on the Playbook chart is taller than 0.05% of price (about 14 NQ points).
- **Models tab.** A volatility map, a 0-100 volatility index, market regimes, the day's usual range, hold or break odds for yesterday's high and
  low, and the snap-back to VWAP. Set before the open from past sessions; each score comes from days the model had not seen.
- **Playbook.** The plan is a thin dashed line that stops at the move left in the day, never candles. Times read 1:00 PM.

## New in 1.44.0

- **Q DATA Pro: overlapping zones are merged.** Every zone that overlaps another, from any box (NDX and QQQ together), becomes
  one zone with one label: `x4  CALL WALL / QQQ CALL WALL / GEX +1.2B +1  21,440-21,468  HOLD`. The most important level
  leads (walls, then 0DTE walls, flip, HOD / LOD, GEX), its color and read are the zone's, and hovering the label lists every
  level inside with its price. A thin line still marks each exact level. New settings group "4. Merge overlapping zones": on / off,
  also merge zones closer than X points, the biggest merged zone (auto 0.15% of price), how many names a label shows.
  Labels that sit close to the one below move further right so they no longer print on top of each other.
- **HOD / LOD.** The live high and low of day, tracked on the chart itself (from the 9:30 open, or the 6 pm Globex open), and
  the projected HOD / LOD (50 / 80 / 95% of paths from here) from the copy.
- **Quant targets.** The Quant lab's gamma playbook targets and its Monte Carlo HOD / LOD (50 / 80 / 95%), each with its own switch.
- Re-add Q DATA Pro on TradingView once (TradingView tab > Q DATA Pro > Copy the indicator), then paste fresh copies.

## New in 1.43.0

- **New look: Q DATA Terminal.** Black screen, amber labels, white figures, monospaced numbers, square panels.
  - **Tabs:** the sidebar is gone. Six groups across the top (Desk, Maps, Options, Volatility, Review, System; Alt+1 to Alt+6),
    and the open group's pages in a strip under them, each with a short code (GEX, EM, PLAY, KEY...). A group remembers the
    page you last had open in it.
  - **Command line:** press / (or Ctrl+K) and type a code or part of a name, then Enter. Type a symbol first to switch both at
    once, for example `SPX GEX`.
  - **Market monitor:** every symbol's price under the header; it flashes green or red when it moves. Click one to switch.
  - **Status line and level wire:** the New York clock, the open symbol, and a scrolling wire of today's level changes.
  - Charts use the same black-and-amber theme.
- **Q DATA Pro: a new TradingView indicator.** One paste-in with four boxes (NDX, QQQ, SPX, spare). Each copy says which
  charts it belongs to, so a box only draws on its own chart: NDX and QQQ (converted) on NQ / MNQ, SPX on ES / MES.
  Layers, each with its own switch: gamma flip, expected move 1 / 2 / 3 SD from the 9:30 open (no straddle), call and put
  wall zones, 0DTE call and put walls, GEX zones, the biggest GEX strikes (only those get a zone and a label; a strike inside
  another GEX zone is added to that zone's label), charm, vanna, activity stacks with 5+ measures, stack zones, the 6
  heaviest volume strikes and the 8 strikes where the most volume came in over the last 30 minutes. Copy it on the
  TradingView tab. The older indicators are unchanged.

## New in 1.42.1

- **No more big blocks.** GEX strike zones are now thin (60% of the normal strike spacing, so about 15 NQ points on
  25-point strikes) and lighter; the biggest strikes are only a shade darker than the rest. Before, a strike far from price
  took its height from the gap to the next strike sent, which could be huge.
- **Biggest zone height.** New last setting in "Show everything, labels inside zones": no zone is drawn taller than this
  (auto: 0.1% of price, about 25 NQ points), centered on its level.

## New in 1.42.0

- **Every level shows, as a zone, with its label inside.** Q DATA NDX / QQQ / SPX, GEX, Key levels, All Tabs, Levels and Day Map
  get a new last group "Show everything, labels inside zones": every level is drawn however far from price (Day Map: not just the
  key kinds, and the 1 sd move too), every level is a see-through zone (no plain lines), and each label sits INSIDE its zone a few
  bars right of the last candle, so you can still read it when price is in the zone. GEX levels, GEX strikes, expected move /
  straddle / sd and HOD / LOD are never hidden by distance, even with "Show every level" off.
- **No line at the strike.** The dotted line in the middle of each zone is gone (switch "Line at the exact level inside each zone"
  back on if you want it).
- **GEX by strike as zones.** Every strike Q DATA sends is now a zone at its own price (blue positive, purple negative, stronger
  color = more GEX), the biggest labeled inside, instead of bars off to the side. "GEX by strike drawn as" brings the bars back.
- With many levels on, the ones nearest price are drawn first, so they never lose out to TradingView's 500-drawing limit.

## New in 1.41.0

- **GEX zones a bit bigger.** Every GEX zone (and GEX strike zone) is now at least 0.06% of price tall (about 16 NQ points), padded evenly around its level. Walls that already span several strikes keep their own shape. Applies to the GEX, Key levels and Q DATA NDX / QQQ / SPX indicators.
- **GEX zone height setting.** New last setting "GEX zone size > GEX zone height (points, 0 = Q DATA size)" in the GEX, Key levels, All Tabs, Q DATA NDX / QQQ / SPX and Day Map indicators: type a number and every GEX zone is drawn that many points tall, centered on its level.
- **GEX by strike: the strikes next to price always show.** At least 15 strikes above and 15 below price always go to the bars, even when they are small, on top of the lowest and highest strikes and the biggest ones.

## New in 1.40.0

- **GEX by strike bars moved off the candles.** They now start past the level labels (Run past the last candle + a 40-bar gap)
  and grow to the right. Change the gap in "GEX by strike: placement". If you update the script in place, set "Bars sit" to
  "Right of price" (TradingView keeps your old choice).
- **Activity stack (Q DATA NDX / QQQ / SPX).** The Activity heatmap's "All measures (combined)" hot spots (new positions, volume,
  open interest, GEX, charm, vanna, dealer delta; calls + puts, strikes within 4%, next 8 expirations) as tight zones: the peak
  strike plus up to 2 strikes each side that hold 85% of its heat. "Stack xN" = how many measures have their own level there.
  New last section "Activity stack" (on by default). The Heatmap shading now blends every measure too.
- **GEX zones sized by the data.** Every GEX level (flips, walls, GEX strikes) is now the price area its gamma covers: halfway to
  the strike below to halfway to the strike above, grown over a next-door strike of the same sign with 60% or more of its GEX.
  A gamma flip covers the gap between its two strikes. About 10-30 NQ points on NDX, wider on QQQ (dollar strikes).

## New in 1.39.0

- **GEX by strike stays put.** The bars no longer hang off the left edge of the screen (which made them slide every time you
  scrolled). By default they now start at the last candle and grow back to the left over the candles ("Bars sit: Behind the
  candles (fixed)"). You can also put them right of price, or back on the left edge, in the new "GEX by strike: placement" group
  at the end of the settings (Q DATA Day Map, NDX / QQQ / SPX, GEX, Key levels, All Tabs).
- **The whole GEX chain, lowest strike to highest.** Q DATA now sends every strike with GEX in the chain (was: within 8% of price;
  past 450 strikes the lowest and highest always stay, then the biggest), and the chart shows them all by default: "Show strikes
  within (% of price, 0 = every strike)" replaces the 2% limit the bars used to share with the levels. The info box says how many
  strikes and the lowest and highest (Day Map: "GEX strikes" row). Re-copy the levels and re-add the indicator once.

## New in 1.38.0

- **Q DATA Day Map**, a new clean paste-in indicator (TradingView tab, under the combined indicators: "Once: add Q DATA Day Map").
  It takes the SAME copy as Q DATA NDX / QQQ / SPX (Copy NDX combined), so one copy feeds both, and draws only three things:
  - **GEX by strike**: every strike's net GEX as a bar on the left of the chart (blue positive, purple negative), biggest labeled;
  - **the key levels of the day**: gamma flips, call / put walls and the 0DTE ones, high / low of day so far, projected HOD / LOD,
    stacked areas, top setup entries and your own levels, GEX ones as zones, each with its HOLD / BREAK / CHOP read
    (optionally the best GEX zones too);
  - **the straddle**: price at the data time +/- the at-the-money straddle of the nearest expiry, shaded between the edges, with
    a meter in the info box: the move from the 9:30 open as a % of the straddle (green, amber past 70%, red past it), today's range
    vs the straddle, and the room left to each edge. 1 sd lines can be switched on too.
- **Time cycle slabs removed** from every Q DATA paste-in (NDX / QQQ / SPX, GEX, Levels, Key levels, All Tabs). Re-add the
  indicator once; the "GEX by strike" settings moved up into the slabs' old place, so check them once.

## New in 1.37.0

- **Every GEX strike, not just the biggest few.** Q DATA NDX / QQQ / SPX, Q DATA GEX, All Tabs and Key levels now get the net GEX of
  EVERY strike within 8% of price (before, only the 6 biggest each side made it to TradingView). They draw as one bar per strike on
  the left of the chart, longer = more GEX, blue for positive GEX and purple for negative, with the 10 biggest in view labeled
  (strike and GEX in dollars; hover for what it means). New "GEX by strike (every strike)" group at the end of the settings: on/off,
  bar length, how many to label, hide strikes smaller than a % of the biggest (0 = show all), transparency and colors. The bars
  follow "Hide levels farther than" like the levels do, and use polylines, so they never take room from the level lines or zones.
  Re-add the indicator once to get it.

## New in 1.36.0

- **Time cycle slabs** under the candles in Q DATA NDX / QQQ / SPX (and the other paste-ins), in a new "Time cycles" group at the
  end of the settings: one row of colored slabs per cycle, top to bottom **90 minute** (Q1-Q4 of each session), **1 hour** (off by
  default), **4 hour** (18, 22, 02, 06, 10, 14 ET), **sessions** (Asia / London / NY AM / NY PM), **day of week**, **week** and
  **month** (off by default). The cycle price is in right now is outlined and shows the time left. Rows only show on timeframes
  shorter than their cycle, the slabs sit just under the lowest candle in view and follow as you scroll, and the day can start at
  18:00 ET (futures, default) or midnight. On by default in Q DATA NDX and SPX, off in QQQ and the older paste-ins so two
  indicators on one chart don't draw it twice. Re-add the indicator once to get it.

## New in 1.35.0

- **IV walls**, three levels read from implied volatility, in one new "IV walls" section of Q DATA NDX / QQQ / SPX, All Tabs and
  Levels (switch it on or off there), and as an "IV walls" family on the Key levels tab:
  - **Vega walls**: strikes holding the most vega (open interest x vega), split into call and put zones like the open-interest zones.
    Where a jump or crush in implied volatility moves the most option value.
  - **IV spikes**: strikes whose IV sits clearly above the strikes next to it on the same expiry (at least 0.6 vol points and 3
    robust standard deviations, with 100+ contracts there), on the nearest two expirations.
  - **Skew flip**: the bottom of the smile, where put skew turns into call skew; one per expiry (nearest, and the first a day out).
  They are not "best zones" (not tested in the Reactions tab), so "Best zones only" hides them, and they never take a slot in the
  Key levels top N or the Stack map. Set an IV walls count in the per-type counts to show them there. Old copies of the indicators
  keep working but need re-adding to show the new section.
- **QQQ always comes out in NQ points.** QQQ levels now go through the NDX data everywhere in the app (QQQ x the NDX/QQQ ratio, then
  the same NQ conversion as the NDX levels), so a typed NQ basis works for QQQ too. With no NQ price or basis saved, NDX and QQQ use
  the NQ fair value implied by the option chain, the same estimate the TradingView copies already used.

## New in 1.34.0

- **One combined indicator per ticker: Q DATA NDX, Q DATA QQQ and Q DATA SPX.** Each holds that ticker's GEX levels, its Key
  levels and every All Tabs section in one paste-in (Key levels already on All Tabs are not drawn twice; "Your levels" has its own
  section). On the TradingView tab use **Copy NDX combined** (or QQQ / SPX), and add each indicator once from the same card. Each
  indicator only accepts its own ticker's levels: paste QQQ levels into Q DATA NDX and it says so instead of drawing them.
- **Distance zones.** In the combined indicators every non-GEX level (expected move, open interest, volume, HOD / LOD, charm /
  vanna...) is a see-through zone only when it is decently close to price (Quick setup > Zones within, auto 0.35%), a thin line
  when farther, and a **small, tight zone** when it is very close (auto 0.1%, height auto 0.012%; both in "Distance zones").
  Break levels (flips, expected move, call volume) keep a dashed border. GEX levels stay zones everywhere.

## New in 1.31.4
- Q DATA Gamma Strategy now actually fills its trades. Pine strategies default to 100% margin, which needs the full contract
  value (about $600k for one NQ) against the $50k starting capital, so TradingView rejected every order: the signals and
  position boxes showed but the Strategy Tester stayed empty. Margin is now 0, as for a futures account.

## New in 1.31.3
- Q DATA Gamma Strategy: the gamma flip and walls now use the last value that reached the chart, even after Q DATA stopped
  tracking that run. They are recomputed every snapshot, so their runs are short and gappy; before, most of a session had
  no flip, the regime stayed on Waiting and no strategy could fire.
- Backtest copies (a past day's GEX or Levels) now keep every run of that day instead of the last 4 per kind, so the flip
  and walls exist from the open onward (still capped by the paste size limit).

## New in 1.31.2
- Q DATA Gamma Strategy: a level now stays usable until the data that replaced it has also arrived (end time + the data delay),
  matching its start. Before, levels that moved often (the gamma flip especially) could end before they ever became usable,
  leaving the strategy with no flip, no regime and no trades.

## New in 1.31.1

- **Q DATA Gamma Strategy draws its levels**: every level and zone it can trade from is now on the chart, not just the flip and walls:
  gamma flip, walls, GEX strikes and GEX zones, projected HOD / LOD, Monte Carlo targets and stack zones (green HOLD, red BREAK, amber
  CHOP), each labeled with its price. Lines start when the level became usable (data time + the 15-minute delay) and show on any day,
  including after the session the levels came from. New Display settings: draw levels, distance from price, show ended levels, zone
  transparency. Re-copy the strategy from the Strat QS tab.

## New in 1.31.0

- **Strat QS** tab (App group): everything for the **Q DATA Gamma Strategy**, a TradingView strategy that trades only from Q DATA's
  levels. Shows the current gamma regime and the levels the strategy will use (flip, walls, biggest 0DTE strike, projected HOD / LOD,
  stack zones near price, high / low already in), one copy button for each of the strategy's two paste boxes, past days for
  backtesting, the strategy script (copy or download .pine), the setup steps and the rules with why each works.
- The strategy: above the gamma flip it fades GEX levels, below it it trades breaks (the regime switches after 15 minutes past the
  flip); it fades the projected HOD / LOD, trades stack zones by their HOLD / BREAK read and plays the afternoon pin toward the biggest
  0DTE strike. Every level is used only 15 minutes after its options data time (the data delay), so past-day backtests never peek
  ahead. Marks every setup, draws each trade as a green / red position box, and alerts on every entry, exit and skipped setup.

## New in 1.30.2

- **Interval map, cleaner dot matrix**: small strikes stay as specks and only the heavy strikes grow into big solid dots, sized to
  the row and column spacing so the biggest just touch. Brighter green and red, a thin blue price line, no glow. Wall tags and the
  gamma flip are now switches (off by default).

## New in 1.30.1

- **Interval map redesigned**: a dark navy dot grid, one dot per strike per moment, sized and brightened by the exposure (green
  positive, red negative). The heaviest strikes of the day glow, get a price tag on the left and a name and size on the right
  (Call wall 153 B, Put wall -150 B...), and hovering shows a card with the time, the futures price and call / put / net GEX.
  New Strikes (20 / 30 / 50 / all) and Style (Dots / Heatmap) settings; the interval now starts at 1 minute.

## New in 1.30.0

- **Interval map** tab (Options group): a time x strike heatmap of one exposure through the day: **GEX, dealer delta exposure (DEX),
  charm, vanna, volume or open interest**, all expiries or 0DTE only, every snapshot or 1 / 5 / 10 / 15 / 30-minute intervals, in
  futures points, with price, the gamma flip and the walls on top. Any stored day; DEX, charm, vanna, volume and OI are saved with
  every snapshot from this version on (earlier days rebuild while their full chains are still stored), GEX works for every day.
- **QQQ options data** is now loaded next to NDX and SPX (free Cboe data, same 15-minute delay). Pick QQQ in the symbol menu;
  every tab, the TradingView copies and the backtest picker work for it. Installs still on the default list get QQQ added once.
- QQQ levels show as **NQ prices** even with no NQ basis saved: they go through the NDX data (NDX/QQQ ratio from the stored
  prices, times NDX's options-implied NQ fair value). Estimated: check one level; a saved basis still wins.

## New in 1.29.0

- **Backtest an earlier day's GEX** on the TradingView tab (Q DATA GEX card): pick a stored day and copy its GEX levels into the
  same Q DATA GEX indicator. Levels start when they appeared that day and stop at that day's 5 pm ET close; zones, Clean and the
  HOLD / BREAK reads are worked out from that day's price, so it also works with TradingView's Bar Replay. Days since 1.24.0 are
  exactly what the indicator showed; older days come from the collector's level log (no zone bands or reads).
- Prices for a past day use the NQ / ES ratio Q DATA now saves with every snapshot, else that day's stored option chain, else
  today's basis with the carry put back (estimated: check one level and use Shift if needed).
- Q DATA GEX, Levels, All Tabs and Key Levels scripts changed (backtest mode): copy the indicator once more.

## New in 1.28.0

- **Copy Key levels** on the Key levels tab: copies exactly what the tab shows (top N key zones, nearest N, per-type counts, or
  all levels with the families you have on) as paste-in text for the new **Q DATA Key Levels** TradingView indicator.
- **Q DATA Key Levels** is built on the same script as Q DATA GEX: every GEX level is a zone, each level starts on the candle it
  first appeared, HOLD / CHOP / BREAK reads on every label, an info box, white / dark chart, and an on/off switch per section
  (gamma flips, walls, GEX strikes, GEX zones, open interest, volume, expected move, charm and vanna, dealer delta, new positions,
  your levels). Add it once from the same card (Copy the indicator script or Download .pine); after that you only paste levels.

## New in 1.27.0

- **Playbook chart is a real trading chart** (TradingView Lightweight Charts, bundled with the app so it works offline):
  drag to move, scroll to zoom, drag the price scale, crosshair with price and time. Candles sit next to each other with no
  empty gaps, and the chart updates in place every refresh without jumping back.
- Every level is a zone with its price tag on the right, its name and what we expect there (BOUNCE, REJECT, CHOP, BREAK) on the
  left, GEX levels marked GEX. Past the last candle the selected plan's projected candles and tags (BUY, SELL, TP1, FADE...).
- Hover a level: what we expect there, where price goes next if it holds or breaks, and what to do in all three plans with
  entry, stop and target.
- Toolbar: plan, timeframe, All levels / GEX / Major + GEX, Now / All data, White chart (for a white TradingView look) and
  Full screen. Tap the chart to unlock it, so page scrolling is never hijacked.

## New in 1.26.0

- **Playbook shows every level.** All Level map levels are on the chart and in the tables (GEX strikes and zones, walls,
  flips, OI, volume, charm / vanna, dealer delta, expected-move edges...). GEX levels are always kept and marked GEX, also when
  they share a price with another level. Filter: All levels, GEX only, or Major + GEX.
- **What we expect at each level.** Every level says what price should do there (BOUNCE, REJECT, CHOP, BREAK UP, BREAK DOWN),
  why, and where price heads next if it holds or breaks.
- **Every level, every plan.** A new table gives each level's role in the Bullish, Bearish and Choppy plans (line in the sand,
  buy the dip, work through, TP1 / TP2, fade the top, range broke...) with entry, stop and target where the plan trades it.
- **Chart.** Twice as tall, starts at the earliest stored price (earlier days too, gaps collapsed, a line at each new day),
  price tags on the right, expected reaction on the left, the selected plan's tags (BUY, SELL, TP1, FADE...) past the dashed
  line, and hovering a level shows what to do there in all three plans.

## New in 1.25.0
- **Q DATA All Tabs rebuilt.** The old All Tabs script would not load in TradingView. It is now built on the same script as Q DATA GEX
  and Q DATA Levels, holding every section of both (each with its own switch, heatmap off by default), with level start times, moves
  and HOLD / BREAK / CHOP reads. Remove the old All Tabs from your chart and add the new one once; then paste as usual.
- **Every GEX level is a zone.** In Q DATA GEX and All Tabs, gamma flips, call / put walls, GEX strikes and GEX zones are drawn as
  see-through zones wherever they are (new last setting "GEX levels are drawn as" switches back to near-price only).
- **New Playbook tab.** A TradingView-style candle chart with the biggest levels as zones and three plans for reacting to them,
  Bullish, Bearish and Choppy, each with its levels, what to do at each, targets and what proves it wrong, plus projected candles
  acting it out. A banner picks the plan that fits today and says why.

## New in 1.24.4
- **Q DATA All Tabs is back**: the classic all-in-one paste-in indicator, now with every tab's levels by default (each tab can be switched off in its settings), sitting next to Q DATA GEX and Q DATA Levels on the TradingView tab.

## New in 1.24.3
- **Levels start at:** new last setting in both indicators: when the data first showed it (default), the 9:30 open, the start of chart
  data, or the last N bars.
- **Every section shows in Clean.** The nearest-levels limit is now per section (default 3 each side), so charm / vanna, expected move
  and the rest are never crowded out by open interest and volume. The nearest expiry's straddle and 1 sd lines are always shown.

## New in 1.24.2
- **Levels start where the data first showed them, even from before the tracker ran.** The app replays every stored snapshot of
  the day in order (each as of its own time), so a level that formed at 10:30 starts on the 10:30 candle and every move shows as a step.
  The Level log is filled the same way. The first replay of a day runs in the background; the TradingView tab says when it is done.

## New in 1.24.1
- **Fix: the indicators drew nothing.** Both scripts read the kind rows one column off, so every level looked hidden. Re-copy both
  scripts once (TradingView tab > Once: add to TradingView), then paste the levels again.

## New in 1.24
- **Two TradingView indicators, both paste-in.** **Q DATA GEX** (gamma flips, call / put walls, 0DTE walls, biggest GEX strikes, GEX
  zones) and **Q DATA Levels** (open interest, volume, expected move, charm / vanna, dealer delta, new positions, HOD / LOD, stack
  zones, Game plan setups, VIX day, Quant targets, plus the Activity heatmap, off until you switch it on). Add each script once; after
  that only the levels are copied (TradingView tab > Copy GEX levels / Copy Levels). The old per-tab, All Tabs, Key Levels, HOD / LOD
  and heatmap indicators are gone.
- **Levels start when they appeared.** Each level starts on the candle of the options data time it first showed up (not when the
  delayed data arrived), and when a level moves the old spot stays as a faded dotted line with a step to the new price. Earlier
  attempts failed because times were stamped on arrival (about 15 minutes late), the tracked list differed from the copied one, a
  one-strike move counted as the same level, and 1.21 dropped per-level times. All four are fixed.
- **Clean, white-chart look.** Zones only near price (auto 0.35% of price), thin lines farther out, the key levels plus the nearest few
  each side, deep colors with soft see-through fills, light label pills with dark text. Every label says what price should do there
  (HOLD: rejects down / bounces up, BREAK: pushes through, CHOP). Settings cut to a short Quick setup, a What to show list and Fine tuning.
- **Alerts when levels change.** One desktop notification per data update describing what changed ("0DTE call wall moved 21,400 ->
  21,450"), with three different sounds: GEX, other important levels, everything else. A banner in the app has Copy GEX / Copy Levels
  buttons. Choose any change, GEX and important, or GEX only. The **Level log** lists every change with its data time.

## New in 1.23
- **All indicators tab.** Every TradingView indicator Q DATA makes, in one place (App > All indicators): the paste-in Key Levels and
  All Tabs indicators (copy the script once, copy the levels each session), plus HOD / LOD, the Activity heatmap and one indicator per
  tab, each with Copy and Download buttons, and one button that downloads every one.
- **Key and GEX levels near price are zones.** The All Tabs and tab indicators draw key levels (flips, walls, high/low of day...) and
  every GEX level close to price as see-through zones. New last settings group **Key and GEX levels as zones**: Near price (default),
  All of them, or Off; what counts as near (auto 0.4% of price); zone height for levels with no band; fill transparency. The Key Levels
  indicator gets a **Zones near price, lines farther** option. New settings are added last, so existing settings stay.
- **Bright, see-through colors.** A vivid palette for every kind of level, a saturation boost, and on white charts only very light
  colors are darkened (and less than before). Zone fills default to about 65 to 72% transparent with bright borders.

## New in 1.22
- **Key levels are drawn as zones.** The paste-in Key levels indicator (now named **Q DATA Key Levels (paste-in)**) draws every level
  as a shaded zone. GEX and call/put wall levels use their real band edges; every other level gets a zone of a set height (auto =
  0.02% of price: about 5 NQ points, 1.25 ES points), with a thin dotted line at the exact price. New **Zones** group in its settings:
  Zones or Lines, zone height, use the level's own band, transparency, border, center line. Added at the end, so existing settings stay.
- **The official indicator is in the app.** Key levels tab > "Paste into the TradingView indicator": **Copy the indicator** and
  **Download .pine** give you the script that the copied levels are pasted into. Add it once; each session copy the levels and paste.

## New in 1.21
- **Key levels indicator rebuilt** (Key levels tab > Pine code, "Q DATA Key Levels"). Same engine as the tab indicators:
  - **Stack zones are back and on by default.** Clean view: where several different kinds of level pile up, a shaded zone replaces
    the lines inside it (hover the zone label for what is inside). Flips, walls and your own levels always keep their line.
    View switch: Clean / Minimal (zones + key lines only) / Zones + every line / Every line, no zones.
  - A row per kind of level (show, color, style, width, **Key**). Every kind is always listed in the same order, so your
    TradingView settings survive re-pasting a fresh copy each session.
  - Only GEX levels and the call/put walls are drawn as shaded bands; everything else stays a single line.
- **The paste-in "Options levels" indicator** gets the same stack zones and Clean view (new "Stack zones (declutter)" group,
  with an editable list of key types). New inputs were added at the end, so existing settings stay put.
- **Readable on a white chart, in every Q DATA indicator** (Key levels, Options levels, every tab indicator, All Tabs, HOD / LOD,
  heatmap): new "Chart background" setting. Auto reads your chart color; on a light background yellows, light blues, white and
  other light colors are drawn darker in the same hue, and translucent labels get dark text.

## New in 1.18.1

- **Checked on Mac and Windows on every release.** The Mac (Apple Silicon and Intel) and Windows builders now run the indicator,
  copy and save tests on a real Mac and a real Windows machine, and the built Mac app is started and made to copy text, save a file
  and list the indicators before the release goes out. Mac copy and Finder calls use full system paths so they work when Q DATA is
  opened from Finder or the Dock.

## New in 1.18

- **Stack zones on every Q DATA indicator.** Wherever enough of the levels you have switched on sit close together, the indicator
  shades an estimated zone and labels it ("STACK 5 kinds - resistance?"). Hover the label for what is inside and why it matters.
  All rules are settings: count different kinds, different tabs or every level; the minimum and "heavy" counts; how close levels
  must be (points or % of price; starts at about 10 NQ points / 2.5 ES points); widest zone; padding; color by strength or by side
  of price; transparency, border, label side; and "only zones" to hide the lines inside them. The table shows the nearest zone above and below.
- **Every setting is yours.** Each kind of level has its own row: show/hide, color, line style and width. Plus label text (name,
  meaning, price), label size, colors and side, price decimals, merging same-price labels, where lines start and end, distance and
  "nearest N each side" filters, table and legend position, size and colors.
- **Easier to read.** Labels say what each level is in plain words (ceiling, floor, should hold, likely breaks...), every setting row
  has a tooltip explaining that kind of level, and a legend table shows what each color on the chart means.
- One color per kind of level (walls, flips and long/short entries got their own rows) so the color settings mean one thing each.

## New in 1.17.2

- **Copy buttons work in the desktop app.** The app window does not reliably allow the browser clipboard, so Copy could fail
  silently. Q DATA now puts the text on the Windows / Mac clipboard itself. In a browser it uses the browser clipboard as before,
  and if every way is blocked, the code is shown in a box to copy by hand.

## New in 1.17.1

- **Download buttons work in the desktop app.** The app window could not do browser-style downloads, so Download .pine (and the
  CSV download) did nothing. Now the file is saved straight into your **Downloads** folder and Explorer / Finder opens with it
  selected. A same-named file is never overwritten (it becomes "name (2).pine"). In a browser it is still a normal download.

## New in 1.17

- **Q DATA All Tabs: every tab's levels in one TradingView indicator.** Use the **Copy all-tabs indicator** button at the top of
  any tab that has levels. In the indicator's settings each tab has its own section with a **Show** switch and a box for each kind
  of level, so you can turn on only what you want. It starts with Stack map, Game plan and Session on.
  - Levels at the same price from different tabs share one label with both names (Look > "One label for levels at the same price").
  - The info table only lists the tabs that are switched on.
  - Paste over the same script in TradingView each session and your on/off choices stay.
- **Q DATA All Tabs is a paste-in indicator (TradingView indicator tab, App group)**, like the Key levels one. Add the script to
  TradingView once (**Copy the indicator**), then each session click **Copy levels** and paste into the indicator's
  **Levels from Q DATA** setting. The script never changes, so every setting you make in TradingView stays put.
  - On the tab you choose which tabs go into the levels (default Stack map, Game plan, Session, HOD / LOD) and each kind's
    show / key / color / style / width. The look travels inside the levels text, so it changes as soon as you paste.
  - Less clutter: the indicator opens in the **Clean** view, shaded stack zones where levels pile up and only the **key** levels
    as lines (flips, walls, high and low of day, projected HOD/LOD 80%, top setup entries, stacked areas; your choice).
    Levels at the same price from different tabs share one line and one label. Zones join within 0.05% of price by default.
  - The levels text is kept under 30,000 characters (hover text, then far-away levels, are left out if needed).

## New in 1.16

- **A TradingView indicator for every tab that has levels, named after its tab.** A **Copy ... indicator** and **Download .pine**
  button now sit at the top of each of these tabs: Stack map (**Q DATA Stack Map**), Level map, Game plan, Bias and plan, Session,
  Regime, Volatility (VIX), Quant lab, GEX by strike, 0DTE GEX, Gamma flip, Charm and vanna, Open interest, Volume, Overnight
  changes, Expected move and Delta exposure. Each indicator shows up in TradingView as "Q DATA <tab name>".
  - Every kind of level on that tab has its own show/hide box in the indicator's settings.
  - Hover a label to see why it is there (for Stack map and Level map: the HOLD / CHOP / BREAK call, the plan and the chance price gets there).
  - Stack map areas are colored by their call (green HOLD, yellow CHOP, red BREAK) and drawn thicker when very stacked. Game plan
    draws each setup's entry, stop and target. Session draws the expected-move cone from the 9:30 open, widening live through the day.
  - Prices are NQ / ES estimates when a futures price or basis is saved, like the tabs. Only GEX and the walls are zones.
  - A small table shows the tab's headline numbers (regime, high/low already in, and so on). The levels are baked in: re-copy each session.
- The Key levels indicator is now called **Q DATA Key Levels**, so all of Q DATA's indicators sort together in TradingView.

## New in 1.15.1
- HOD/LOD indicator compiles again (the Monte Carlo loop no longer hides its random-number state; that caused CE10123).
- HOD/LOD indicator opens in a **Clean** view: only the open, +/-1 and +/-2 sd, the 0DTE walls and flip, short labels and a short table. Set View to Full for everything, or Table only to draw nothing on the chart. Every level is always in the Data Window and in TradingView's Export chart data.
- HOD/LOD tab: **Download levels (CSV)** saves every level on the tab (ladder, projected HOD/LOD, walls, moves) with index and futures prices and chances.

## New in 1.15

- **Volatility (VIX) tab.** The whole VIX family from Cboe's free files: VIX1D (today), VIX9D, VIX, VIX3M, VIX6M, VXN (the
  Nasdaq-100's own VIX) and VVIX. A regime label from the shape of the curve (Calm, Normal, Tense, Stressed, Panic from VIX/VIX3M),
  each index's change and where it sits in the last year, the typical NQ day in points (VXN adjusted by today's VIX1D/VIX), and
  plain-English flags: event day, trouble priced for the next 9 days, VIX able to spike (VVIX), a big one-day jump in fear.
- **Earnings tab.** When the biggest Nasdaq-100 companies report (dates and before/after the bell from Nasdaq), how far each one's
  options say the stock will move (the straddle of the first expiry after the report, plus the event-only part), and what that
  alone moves NQ: index weight x implied move x NQ. Nights where several giants report together are added up. Weights apply the
  Nasdaq-100 capping rule to market caps; type your own to replace any of them. Settings: `MARKET_EXTRAS`, `EARNINGS_NAMES`.
- **Replay tab.** Replay any stored session snapshot by snapshot: the GEX profile, the walls and the flip as they stood at each
  moment, against price. Play, pause, speed, a slider and arrow keys, plus a timeline of every wall move, flip crossing, wall touch
  and dealer-gamma flip; click one to jump there.

## New in 1.14.1

- Data fixes after a check against the live Cboe files: the data time (Cboe's file time is UTC), expired same-day options are
  dropped once they expire, and gamma is recomputed exactly instead of using Cboe's rounded value. See Calculation notes.

## New in 1.13

- **+ Window** (top bar): opens another Q DATA window on the page you are on, inside the same app, so you can keep two pages side by side or one on each screen (for example Game plan and Stack map). Each extra window keeps its own page; the main window opens where you left it. In a web browser it opens a new tab.

## New in 1.12

- **Game plan tab** (second in the menu). Every tool works as one team: each possible trade at the stacked areas and key levels gets a vote from the Coach (gamma regime), Scout (how stacked), Reach (chance price gets there), Timekeeper (is the high or low already in), Referee (mean-reversion test), Odds maker (Monte Carlo from the entry), 2nd opinion (NQ against ES), Clock (charm into the close) and Film room (how that level type has held). The best two or three come out as cards with entry, stop and target in NQ, the odds and a grade (A, B, C); areas to stay away from are listed with the reasons. Every top card is logged once per half hour and graded against what price did next, so the track record shows whether A cards really beat C cards. My own rules, not backtested.

## New in 1.11

- **Stack map tab.** Every level the app makes goes in (GEX, walls, the gamma flip, open interest, volume, expected moves, charm, vanna, dealer delta, new positions, the HOD/LOD ladder and projections, yesterday's high, low and close, today's open, high and low, activity hot spots, your own levels). Only areas where several DIFFERENT kinds line up are shown, on a chart and as a list with the HOLD / CHOP / BREAK call, the plan and the chance price gets there. A kind counts once, so a stack means different reasons lining up.
- **Is the high or low already in?** The chance today's high (and low) so far is still the high (low) at the close, on the Stack map and HOD/LOD tabs and in the HOD/LOD TradingView indicator.
- **Zones only for GEX and the walls.** Open interest, volume, expected move, charm, vanna, dealer delta and new-position levels are single lines now, and nearby lines are no longer merged into big zones (only levels at exactly the same price share a line). Same in the TradingView levels export.

## New in 1.10

- **Level map, rebuilt without candles.** Every key level from highest to lowest with the price in NQ, its call (HOLD as support or resistance, CHOP, or BREAK), a plain plan for what to expect when price gets there and where the fade or the break should go next, why, the chance price reaches it today, and its track record. Filter by call and by reach.
- **History, rebuilt.** Pick a day: how big it was against the expected move and whether the morning's regime call was right; price with the gamma flip, walls and expected-move edges through the day; every time price reached a level and whether it held or broke 30 minutes later; and how the main numbers moved, with what each one means.

## New in 1.9

- **HOD / LOD: moves we may encounter.** The path up and the path down through the key levels, each with its respect / chop / disrespect call, the chance of a touch and why; the chance of staying between the nearest levels until the close; and the data behind it (gamma regime, range used, time left, charm into the close, vanna, dealer delta, scheduled events) with what each means for the move.
- **Charm and vanna in NQ points.** Every bar's hover shows the NQ price, the NDX strike and the size; the zones table has an NQ column. With no NQ price or basis saved, NQ prices are the fair value implied by the option chain (put-call parity carried to the futures expiry). The same conversion now feeds the HOD / LOD, Level map, Quant lab and Chart read tabs.
- **Tap to control the charm and vanna charts.** They start locked so scrolling the page never gets caught by a chart; tap a chart to zoom or drag it, tap outside to lock it again. Hover works either way.
- **Monte Carlo fan.** The Quant lab now draws the simulated paths to the close, the 5/25/50/75/95% bands, the stop and 3 R lines, and where all the paths finished.

## New in 1.8

- **Chart read tab**: paste (Ctrl+V), drop or choose a screenshot of your TradingView chart and get it back marked up: every Q DATA level tagged RESPECT, CHOP or DISRESPECT, what your candles already did at each one, and projected candles after your last candle acting the calls out, plus a downloadable marked-up image. Claude reads the picture through your own Anthropic API key (add it once on the tab; it is stored only in your .env as ANTHROPIC_API_KEY, a few cents per read; CHART_READ_MODEL picks the model). Q DATA makes the calls from today's options data, the same way as the Level map.

## New in 1.7

- **Level map tab**: a candle chart of the session (built from the prices the app stores) with every key level tagged RESPECT, CHOP or DISRESPECT, and projected candles after the last real one acting the calls out, plus a faded alternate path where the first level goes the other way. The call comes from the 0DTE gamma regime and the dealer gamma at each level; the table shows why, how strong, and how often that level type held in the app's own touch log. Scenarios, not forecasts.

## New in 1.6

- **HOD / LOD tab**: the projected high and low of the day. A ladder from the 9:30 open at 0.5 to 2.5 standard deviations of the day's expected move (priced near the open, so the levels stay put), the chance each level gets touched at the open and now, the 0DTE walls, and the 50% / 80% / 95% projected high and low for the rest of the session.
- **HOD/LOD TradingView indicator** (Copy HOD/LOD indicator): the same ladder anchored to your chart's real 9:30 open with live chances, the gamma-regime playbook and regime flips, the 0DTE walls and flip, a mean-reversion test, a Monte Carlo of targets against your stop, and an ES/NQ principal-component split. The expected move is pasted as a share of price, so it works on NQ, MNQ, ES and MES without a basis. Re-copy each session.
- **Quant lab tab**: take profit by gamma regime (short gamma = trend day, aim far, one trade; long gamma = range day, fade failed auctions, 1 to 3 R), the mean-reversion test (t statistic must be below -2.9, half life in minutes), a Monte Carlo of target-before-stop-before-the-close for 1 to 12 R, and NQ against ES from the eigenvectors of their return covariance.
- None of it is backtested; each view says what it assumed.

## New in 1.4

* **Q DATA for Mac:** Apple Silicon and Intel builds in every release, with a menu bar icon, open at login, and the same automatic
  updates. See *Desktop app (Mac)* below.

## New in 1.3

* **Activity heatmap** (replaces the old Heatmap tab): strike by expiry for new positions (open interest change since the last
  session), volume, open interest, modeled GEX, charm, vanna or dealer delta. It shows where the activity is concentrated: hot-spot
  bands, the activity center, and how much sits above or below price, each with its NQ / ES price once a basis is saved.
* **Charm and vanna** tab: modeled dealer flows by strike, how much dealers would need to buy or sell by the close from time
  passing alone, and what a 1-point IV drop would force. All labelled as estimates.
* **New level types:** charm zones, vanna zones, dealer delta zones and new-position zones. Each has its own count on Key levels and
  its own settings group (show, max levels, colors, width, style) in the TradingView indicator. Re-paste the indicator code once.
* The app now stores each day's per-contract open interest, so new positions fill in from the next session on.

## New in 1.1

* **0DTE GEX** tab and level types: gamma from today's expiry only, with its call wall, put wall and flip (also in the paste text
  and the TradingView indicator, with their own colors in the GEX settings group).
* **Session charts:** net GEX by strike through the day with price on top, price inside the expected-move cone, dealer gamma at
  the current price, and cumulative call vs put volume.
* **Before the open:** the gamma curve (all expiries and 0DTE), overnight change in GEX and open interest by strike, and IV / skew
  across sessions.
* **Scorecard:** how often each level type held after a touch and by how much, and each day's opening regime against its real range.
* **Daily bias** now opens with the written case: why the day may go up, why it may go down, the context, and a bullish and a bearish
  plan (trigger, targets, what proves it wrong).
* **Journal:** log trades; the app records the nearest level, regime, bias and gamma side, and groups your results by them.
* **Phone access** tab: turn on password-protected access, with a QR code, and Tailscale for access from anywhere.
* The Q DATA loading window, your icons on the tabs, and the Q DATA icon on the desktop shortcut, tray and taskbar.

## Desktop app (Windows)

The same dashboard as a normal Windows program: its own window, an icon in the system tray, optional start with Windows,
and automatic updates. No Python, no .bat files.

* **Install:** run `NQ-ES-Options-<version>-Setup.exe` from the GitHub release. It installs for your user only (no admin). Windows
  may show "Windows protected your PC" the first time because the installer is not code-signed: click **More info**, then **Run anyway**.
* **Window and tray:** closing the window keeps the app running in the tray, still collecting data. Right-click the tray icon for
  Open, updates, **Start with Windows**, the settings folder, and **Quit**.
* **Your files:** settings (`.env`), the database and logs are in `%LOCALAPPDATA%\NQ-ES Options` (tray: *Open settings folder*).
  Updates never touch that folder. To keep your old data, close the app and copy `.env` and the `data` folder from the old project
  folder into it.
* **Updates:** the app checks GitHub when it starts and every 4 hours. A new version downloads in the background and installs by itself
  when the app starts, or after 16:30 ET on weekdays and any time on weekends, so it never restarts during the session. A bar at the
  top of the page and the tray menu also offer **Restart and update** right away. Set `AUTO_UPDATE=0` in `.env` to only be told.
  A private repository needs `UPDATE_TOKEN=<token>` in `.env` (a fine-grained GitHub token with read access to that repo's contents).
* **Making a release:** raise `__version__` in `backend/version.py` and push to main. GitHub Actions runs the tests and, when that
  version has no release yet, builds the installer on Windows (`installer/build.ps1`: PyInstaller, then Inno Setup) and the Mac
  apps (`installer/build_mac.sh`), and publishes release `v<version>` with all of them, which the apps update from.
* **The old .bat version still works** from the project folder and keeps its files there. The desktop app removes the old
  "start at sign-in" task the first time it runs, so the two do not both start.


## Desktop app (Mac)

The same app for macOS 11 or newer, on Apple Silicon (M1 and later) and Intel Macs: its own window, an icon in the menu bar,
optional open at login, and automatic updates. No Python needed.

* **Install:** from the GitHub release download `Q-DATA-<version>-macOS-arm64.dmg` (Apple Silicon: Apple menu > About This Mac
  shows an "Apple M..." chip) or `...-macOS-x86_64.dmg` (Intel). Open it and drag **Q DATA** onto **Applications**. Open it from
  Applications, not from the download window, or updates can't replace it.
* **The first time you open it** macOS says it can't verify the developer, because the app is not signed with a paid Apple
  developer account. Click **Done**, then go to **System Settings > Privacy & Security**, scroll down, and click **Open Anyway** next to
  Q DATA (once). Or in Terminal: `xattr -dr com.apple.quarantine "/Applications/Q DATA.app"`. After that it opens normally, and the
  updates it downloads itself don't ask again.
* **Window and menu bar:** closing the window (or Cmd+Q) keeps the app running in the menu bar, still collecting data. Click the
  menu bar icon for Open, updates, **Open at login**, the settings folder, and **Quit**. Clicking the Dock icon brings the window back.
* **Your files:** settings (`.env`), the database and logs are in `~/Library/Application Support/Q DATA` (menu bar: *Open settings
  folder*). Updates never touch that folder.
* **Updates:** the same schedule as on Windows. The app downloads the `.zip` for its chip, waits until it has quit, puts the new
  Q DATA in place of the old one in Applications, and opens it again.
* **Phone access:** when you turn it on, macOS may ask whether Q DATA may accept incoming network connections: click **Allow**.
* **Building:** `installer/build_mac.sh` (PyInstaller, then a `.dmg` and an update `.zip`). The release workflow runs it on an Apple
  Silicon and an Intel Mac, opens each built app once with `--smoke-test` to check it starts, and adds the files to the release.

## What each part does

| Part | File(s) | Job |
|---|---|---|
| Providers | `backend/providers/cboe.py`, `massive.py` | Cboe (default, free, no key) downloads a public JSON file per underlying. Massive uses your key. Both return the same normalized chain. |
| Collector | `backend/collector.py` | One background thread polls the provider, stores a new snapshot only if the content changed, then recalculates. |
| Freshness | `backend/services/freshness.py`, `market.py` | Judges age from the provider's own timestamps against the NYSE calendar (weekends, holidays, early closes, daylight saving). |
| Analytics | `backend/services/analytics.py` | GEX, gamma flip, delta exposure, open interest, volume, IV, expected move. Pure functions, easy to test. |
| Mapping | `backend/services/mapping.py` | Converts ETF or index levels to futures estimates with a ratio or basis and reports warnings. |
| Database | `backend/database.py` | SQLite file in `data\`. Keeps snapshots, prices, metrics, and provider errors. |
| API | `backend/api.py` | The only thing the browser talks to. Interactive docs at http://127.0.0.1:8000/api/docs |
| Dashboard | `frontend\` | HTML, CSS, JavaScript. It never sees the provider key. |

Data path: Massive -> provider -> collector -> SQLite -> analytics -> FastAPI -> dashboard.

## IV by strike and the volatility surface

* **IV by strike** draws one cleaned line per expiry. It uses out-of-the-money options only (puts below the price,
  calls above), drops zero-bid and wide-spread quotes, averages duplicate strikes, and removes isolated spikes.
  A note under the chart counts exactly what was dropped. Untick the boxes to see the raw picture.
* **Vol surface** shows the same cleaned IV as a rainbow 3D surface (with term-structure and skew lines on the walls) or
  as a heatmap. Gaps are filled by straight lines between neighbouring strikes of the same expiry; nothing is extrapolated.
* To see more expirations or a wider strike range, raise `MAX_DTE` and `STRIKE_WINDOW` in `.env` (defaults: 30 days, 12%).

## Reading the numbers

* **Every panel shows** provider, symbol, source time (when the provider says the data was made), retrieved time
  (when this app received it), calculated time, and a status: live, delayed, closed last session, stale,
  daily snapshot (open interest), or no source time. Refreshing the page never makes old data look new.
* **Open interest** is the end-of-previous-day figure. It does not change during the session.
* **GEX and delta exposure are modeled.** Open interest does not reveal who owns contracts. The sign comes from the
  scenario you pick (standard: calls +, puts -). Formula: gamma x open interest x multiplier x spot^2 x 0.01.
* **Cboe gamma is recomputed.** Cboe rounds gamma to 4 decimals, which for NDX and SPX options (gamma around 0.0001) is
  mostly rounding: on a live file it moved SPX total GEX by 30%. The app recomputes gamma exactly from Cboe's implied
  volatility (Black-Scholes, the same model as the gamma flip); the GEX tab counts these as "modeled gamma".
* **Expired options are dropped.** Cboe keeps a day's options in its file overnight after they expire, with greeks still
  attached. They are removed at 4:00 PM ET (9:30 AM for the AM-settled NDX/SPX monthlies) so walls and GEX never come
  from contracts that no longer exist.
* **Cboe's two clocks.** The index's last trade time in the file is Eastern; the file's own "timestamp" is when Cboe wrote
  it, in UTC, and keeps moving all night. The data time shown is the older of the two, so after the close it is the close.
* **Gamma flip** re-prices gamma at hypothetical prices and looks for a zero crossing. If none exists, it says so.
* **Expected move** is a statistical estimate: the ATM straddle price and spot x ATM IV x sqrt(time).
* **Getting NQ numbers fast:** on the Levels tab type the **basis** once (NQ minus NDX, read from TradingView at the same
  moment) and press Save basis. Every level then shows as an NQ number, and **Copy NQ levels as text** copies them. The
  basis drifts by a few points during a session, so retype it now and then (a warning appears after 6 hours).
  Typing an NQ price instead also works; whichever you typed last is used.
* **Mapped futures levels are estimates.** The futures price is typed in by you on the Levels tab (this version has
  no futures data feed). If your options data is 15 minutes delayed, enter the futures price **as of the ETF
  timestamp** (shown on the tab) or the mapping will be flagged asynchronous. Mapping error is measured
  automatically once at least 11 paired observations are stored.

## Provider notes

* **Cboe (default).** Free delayed quotes, about 15 minutes behind, one file per underlying. `_NDX` (Nasdaq-100 index
  options) maps to NQ and `_SPX` maps to ES using a basis between the index and the futures price. `QQQ` and `SPY`
  also work (use a ratio). Open interest is the previous day's figure. The snapshot's own timestamp is read as
  Eastern Time and used for freshness; if it is missing the panel says "no source time". Check Cboe's terms for
  their data before sharing or redistributing it. This app is local and personal.
* **Massive.** The option chain snapshot is documented as not included in the free Options Basic plan. Index options
  need the `I:` prefix. Verify plans on massive.com/pricing. Trades and quotes (needed for a true net drift) are separate
  entitlements; diagnose.bat tests them for your key.
* **Cboe does not offer futures options.** NQ and ES option chains (CME) are not part of this free source.
* Add another provider by writing a class like `CboeProvider` that implements `fetch_chain`.

## Daily tools

* **Daily bias** tab: a plain-English bullish / bearish / mixed reading built from the walls, put/call volume, skew change and term
  structure, with a confidence rating, what would change the view, and cautions. It is context, not a forecast; the thresholds
  are rough rules I chose and have not been tested against outcomes.
* **Pre-market sheet** tab: one page with the verdict, every level in NQ estimates (with distance from price), unusual volume
  and signals. Use **Print / save as PDF**.
* **Pine export** (Levels tab): **Copy Pine code** or **Download .pine** gives a TradingView Pine v6 indicator with today's levels
  in NQ points. Paste it into the Pine Editor, add it to the chart, and repeat each session. It was not compiled by TradingView
  from here; if TradingView shows an error, send it to me.
* **TradingView indicator** (`tradingview\\options_levels_indicator.pine`): paste it into the Pine Editor once. After that, each
  session open the Levels tab, copy the text from the box under the table (headed "Paste into the TradingView indicator") and paste it into the indicator's settings
  (Levels box). No code editing. Each line starts when THAT level first appeared (the Levels tab shows it in the "Shown since"
  column) and ends in a small block at the current candle; nothing extends to infinity. A level that is still there keeps its
  start time as its value drifts a little; a level that moves a long way starts a new line. Times are when this app first saw the
  level, so they begin when you first run it each session. There are checkboxes per level type and a distance filter.
* **Open interest and volume by expiry:** on the Levels tab, **Open interest and volume strikes by expiry** adds, for each of the next
  1 to 5 expirations on its own, the biggest call and put open-interest strikes and the biggest total, call and put volume strikes.
  They are labeled with the expiry date (for example "OI call 10/18") and drawn dashed in the TradingView indicator, using the
  open interest and volume colors and checkboxes. Turn it off with Off.
* **GEX call-wall and put-wall ZONES:** the old "Largest call/put GEX strike" lines are now bands. A strike is a wall strike when its
  bigger side (call or put gamma) is at least 30% of the biggest single-side GEX. Wall strikes next to each other (no more than one strike
  skipped) become ONE band, and the side with MORE wall strikes in it decides its type, so call wall, put wall, call wall is a call-wall
  zone (a tie goes to the larger total GEX). The band runs from the lowest to the highest wall strike, widened by half the local strike gap,
  and never reaches more than 0.3% of price either side of its strongest strike (a bigger run is split into several zones). **Strikes kept
  per type** sets how many zones per side (up to 3). Zones show as a range in the table, a shaded band on the price chart, and a shaded
  box in the TradingView indicator (green call-wall zones, red put-wall zones, with a checkbox). Plain levels inside a band are listed
  under it in key-level mode instead of being drawn again.
* **Open interest and volume are zones too:** the single "High call/put open interest" and "High session volume" lines are now call-side and
  put-side ZONES built exactly like the GEX wall zones (strikes at least 30% of the biggest, neighbours merged with at most one strike skipped,
  more strikes on one side wins the type, a zone starts and ends on its own side, width capped near 0.3% of price either side of its
  strongest strike). Colors: call OI light orange, put OI dark orange, call volume teal, put volume pink. The same applies to the per-expiry
  levels (one call and one put zone per expiry for open interest and for volume, labelled with the date) and to mid-size levels (zones whose
  total is 25% to 70% of the biggest zone on their side, at least 300 contracts of open interest or 50 of volume at their peak strike).
  Per-expiry total volume is now split into its call and put zones. In key-level mode, bands that overlap by half or more are merged into one
  that shows every name ("Call wall zone / Call OI zone / +GEX zone") with a bonus for the agreement. The gamma flip, expected-move
  edges and levels you type stay single lines (they are not built from strikes); the flip and your own levels are never hidden inside a band.
* **Positive and negative GEX zones:** built the same way from the NET gamma at each strike (calls minus puts under the chosen sign
  scenario): strikes next to each other form one band, the sign with more strikes decides positive or negative, and a band starts and ends
  on a strike of its own sign (an opposite strike sandwiched inside is absorbed; one at the edge forms its own zone). Blue = positive GEX zone,
  violet = negative GEX zone, in the table, on the chart and in the indicator (own checkbox). Same width cap as the wall zones.
* **Market overview tab:** the daily bias for EVERY symbol in `CBOE_UNDERLYINGS` side by side, using the same rules as the Daily bias tab:
  verdict, score, confidence, day type, gamma flip, call/put wall zones, positive/negative GEX zones, expected move, and an
  "Open full daily bias" button. It also says whether related symbols agree (NDX with QQQ, SPX with SPY, and the Nasdaq group against the
  S&P group); symbols with stale data are left out of those checks. Agreement between NDX and QQQ is a consistency check, not independent
  confirmation, because they are highly correlated. To add QQQ and SPY, set `CBOE_UNDERLYINGS=_NDX,_SPX,QQQ,SPY` in `.env` and restart
  (each symbol is one more download per cycle; ETFs map to futures with the ratio method, which needs a typed futures price).
* **Change it in TradingView:** the indicator has a settings group per kind (Gamma flip, GEX, Open interest, Volume, Expected move,
  Levels you typed in) with Show, **Max levels**, color(s), width and line style. Max levels keeps the highest-scoring levels of that kind
  (0 = all). Each pasted row now ends with its score and kind (`..., score, family`), which the indicator uses for this. Older pasted text
  still works (no score: nearest to price first). Pick **Send extra, trim in TradingView** in the app's Show menu so the indicator has
  enough levels to choose from.
* **Far zones become lines:** in both indicators, a zone (expected move, call/put, GEX) whose nearest edge is farther than the
  **Zones farther than this % from price are drawn as a line** setting (default 1%) is drawn as one line at its main price, without the band.
* **Per-type counts:** the **Show** menu also has **GEX-heavy** (GEX 8, open interest 2, volume 1, expected move 2), **Balanced** (3/3/2/2) and
  **Custom counts...**, which shows a number box for each kind (0 to 20). Within each kind the highest-scoring zones are kept. A zone where several
  kinds line up uses one slot. The gamma flip and levels you typed in are always shown and use no slot. With a GEX count set, the app also builds
  more GEX candidates (about half the count per side) so there is enough to fill it. The paste text, Pine export, chart, pre-market sheet and
  alerts follow it, and your counts are saved in the browser.
* **Nearest N:** the **Show** menu on the Levels tab also has **Nearest 8 / 14 / 20 / 30**, which keeps the N zones closest to price (a band price
  is inside counts as distance 0). It changes the table, the price chart, the paste text, the pre-market sheet, the alerts and the TradingView
  export together; a line above the table says how many are showing out of how many exist. If you ask for more than exist (for example Nearest
  30 when only 15 zones exist), you get all of them: raise **Strikes kept per type**, **Mid-size levels** or the by-expiry and move menus to
  create more. The old chart-only selector is gone because it did not change the paste text.
* **Key levels only (default):** the Levels tab **Show** menu defaults to the top 10 zones instead of every level. Each level gets an
  importance score (size compared with the biggest level of its kind, times a type weight, times closeness to price: full inside about
  one expected move, fading to 35% beyond two). Levels within 0.10% of price of each other merge into one **zone** named for what lines
  up there (for example "Gamma flip / Put GEX / GEX-"), and agreement between different kinds of level adds to the score. The score is
  shown, and the table lists every member of each zone. The weights are my own judgement, not tested evidence; they decide what is
  shown first. Choose **All levels** for the full list. The paste text, price chart, pre-market sheet and alerts all follow this setting.
* **Mid-size levels (variety):** the **Mid-size levels** menu on the Levels tab (default 2 per type) adds strikes that are clearly
  meaningful but not the biggest: at least 25% and at most 70% of the biggest strike in their group, a local peak, at least 300
  contracts of open interest or 50 of volume, and at least 0.15% of price away from other chosen strikes of the same type. They exist
  for combined expirations and for each expiry on its own (labels end in "mid"), have their own checkboxes, and are drawn lighter
  and dashed in the TradingView indicator. Set it to Off for just the top levels.
* **Missing a level you can see in another app?** The Levels tab keeps the top 2 strikes per type by default. Raise **Strikes kept
  per type** (up to 10), and note that GEX now also lists the biggest call-side and put-side strikes separately (a strike with
  huge call AND put gamma nets to almost zero, so the net list hides it). **Add your own level** types in any price you want to
  see (in index units, or in NQ points once a basis is saved); it appears in the table, chart and indicator text and can be removed
  with its x button. Other apps also differ in expiration (for example today's expiry only), dealer-sign assumption, and weighting:
  use the Expiration box at the top to limit the levels to chosen expirations.
* **Scenarios side by side** (Gamma flip tab): flip from open interest versus today's volume. Flipping the dealer sign does NOT
  move the flip level; it only changes which side is calmer, so the comparison that matters is the weighting.
* **Level reactions** tab: the first levels of each session are kept, and the app records what price did after touching them.
  It needs weeks of running to say anything; samples under 10 touches are marked "too few to conclude".
* **Levels through the day** (History tab): price with the flip, walls and expected-move edges as they changed.
* **Alerts** (button at the top): a banner, optional sound and optional desktop notification when price comes within a set
  percentage of a level. The page must be open in a browser tab; alerts use delayed data and pause when the market is closed.

### Regime

* **Regime tab** (also a line on every Market overview card and on the pre-market sheet): is today a pinned, mean-reverting day or one that can
  trend and expand? A visible scorecard, not a forecast, with my own thresholds and not backtested. Each measure gets a lean from unstable to calm:
  **gamma** (price above or below the estimated flip; within 0.25% of it the label is "Transition"), **volatility level** (3-week at-the-money IV
  against its own stored history once about 10 sessions exist, otherwise rough fixed ranges for the Nasdaq 100 and S&P 500), **term shape**
  (contango is calm, backwardation is stress or an event), **skew change** (a rise of more than 1 point), **range so far today** versus the
  expected move, and a **scheduled event** today. Total 3 or more: Pinned and calm; 1 to 2: Calm; 0 or a split: Mixed; -1 to -2: Leaning unstable;
  -3 or less: Trending, expansion risk. Confidence depends on how many measures are available and agree, and is held down when total gamma and the
  flip disagree or the data is stale. The tab also lists which zones price is inside and what would change the label. The volatility history
  (a 3-week IV figure) is stored every cycle, so the comparison gets better as sessions accumulate.

### Reading, zooming and remembering

* **Every tab has a "What is this tab?" line** under its title: what it shows and how to read it, in plain English. Tabs are grouped (Today,
  Options data, Volatility, Review).
* **Zoom:** every chart has Zoom +, Zoom -, Reset and Full screen buttons above it, plus the mouse wheel (zoom), dragging (select an area) and
  double-click (reset). 3D views rotate with a drag. Your zoom and rotation are kept when the page refreshes by itself every 20 seconds, and
  the refresh waits while you are typing, have the paste box selected, or have just used a chart. **A- / A+** at the top change the text size
  of the whole page (Ctrl and + also work).
* **Settings are remembered** in your browser: the tab and symbol, the Levels Show menu and level families, the by-expiry, mid-size and
  expected-move menus, the heatmap and IV settings, the text size and which sections are open. **Vol surface** starts on **Both** (3D and
  heatmap together) and keeps whatever you pick. The published web page also keeps its volume window and heatmap choices, and its charts zoom
  with the mouse wheel.
* **If the page looks old after an update:** press Ctrl+F5 once. From then on the app tells the browser to re-check the page files every load.
  A menu change made while the page is still loading is queued and applied afterwards instead of being lost.
* **Levels tab:** one toolbar (Show, plus six on/off chips for families of levels instead of nineteen boxes), then collapsible sections for the
  extra settings, your own levels, the NQ conversion and the paste box, then the table with a score bar.

### Expected moves, events and phone access

* **Expected move tab:** a plain-English explanation written with today's real numbers, a cone chart, and a table for the next 6
  expiries showing the straddle move, 1 sigma and 2 sigma, and the price levels UP and DOWN for each (plus your futures estimate
  once a basis is saved). The straddle is what the market charges for a move either way; 1 sigma is spot x ATM implied volatility x
  the square root of the time left, and under the bell-curve assumption price ends inside it about 68% of the time (2 sigma about 95%).
  Real markets have fatter tails, so 2 sigma means "unusual", not "impossible". On the Levels tab, **Expected-move ranges by expiry**
  adds them as ZONES, not lines: for each expiry and each direction an **Expected move zone** (the band between the straddle price and the
  1 sigma move, which are two estimates of the same expected move; widened to 5% of the distance if they nearly agree) and an **Extended
  move zone** (the band from 1 sigma out to 2 sigma, unusual territory). Labels look like "Expected move zone up 10/18" and "Extended move zone
  down 10/18". They are drawn as shaded boxes on the chart and in the TradingView indicator (own light-blue colors, "Expected move" checkbox).
  Several expiries stack as nested bands; use 1 or 2 expiries, or key-level mode, if it gets busy.
* **Events tab:** a list you maintain. A banner on every screen warns when a high-importance event is today, and the pre-market sheet,
  the daily bias (as a caution, never a change to the verdict) and the expected-move table mention events. The starter list (FOMC
  decisions, CPI, jobs, PPI, options expirations) came from published calendars on 2026-10-16: check it against federalreserve.gov
  and bls.gov. Removed events do not come back.
* **Phone access (same Wi-Fi):** in `.env` set `HOST=0.0.0.0` and `ACCESS_PASSWORD=` to a password of 8+ characters, then restart. The
  app refuses to start with an open HOST and no password. When Windows asks, allow Python on PRIVATE networks only. The black window
  prints the phone address (for example http://192.168.1.20:8000); open it on the phone and sign in once (stays signed in 30 days). This
  PC is not asked for the password (set `ACCESS_LOCAL_BYPASS=0` to ask here too). After 5 wrong passwords an address is locked out for
  5 minutes. Traffic on your Wi-Fi is plain http, so use it only on your home network and never forward the port on your router.

### Start automatically

Double-click **install_autostart.bat** to start the app silently (no window, no browser) each time you sign in to Windows. Your PC
must be on and awake during market hours for data to be collected. **remove_autostart.bat** undoes it and **stop.bat** stops it
right now. The log is `logs\background.log`.

## Also included

* **Heatmap** tab: strike by expiry grid of volume or open interest (calls + puts, calls, puts, or calls minus puts), with a
  price line. Colors are compressed so one huge cell does not hide the rest; hover shows exact contract counts.
* **Open interest** by strike with call and put bars, plus the change between stored sessions.
* **Volume** by strike with an "unusual volume" flag. The flag compares each strike with the rest of today's chain (robust
  z-score); it is not a comparison with past days.
* **Levels** table (mapped to futures) and a chart of this session's price with the key levels drawn over it.
* **Expected move** with the actual move so far, as a share of the expected move.
* **Delta exposure** by strike and at hypothetical prices.

## Not included (honest list)

Trade-level options flow (Cboe's free files have the last trade per contract, not a trade tape), a historical volume baseline
and IV percentile (they fill in after the app has run for days), historical volatility, session highs/lows, a futures price
feed, price-reaction studies, and any probability or scenario scoring. Each is shown as unavailable instead of faked.

## Troubleshooting

| Symptom | Fix |
|---|---|
| "Python is not installed" / "Python was not found; run without arguments to install from the Microsoft Store" | Install Python from python.org (tick Add python.exe to PATH), close the window, and run the file again. |
| Massive says "not set up" in the dropdown | There is no key in `.env` yet, or `PROVIDERS` does not list `massive`. |
| "No data has been received yet for this underlying" | Read the line under it: it says whether the first download is still running (Cboe's files are big; wait up to a minute), the last download failed (the error is shown), or a file arrived without a usable price. Then open the Status tab and `logs\\app.log`, and run diagnose.bat. |
| Dashboard says no data | Open the Status tab and run diagnose.bat. `network` means Cboe could not be reached from your PC (firewall or internet). |
| Status "stale" while the market is open | The provider stopped returning new data, or your plan setting does not match (delayed vs realtime). |
| Charts missing | The chart script loads from the internet; check your connection. |
| "Address already in use" / port 8000 busy | The app now handles this itself: if the dashboard is already running it just opens it, and if another program holds the port it uses the next free one. To fully restart, run stop.bat first. |

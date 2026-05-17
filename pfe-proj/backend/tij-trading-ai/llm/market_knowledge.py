"""Static market knowledge injected into the LLM context when live data is unavailable.

This file gives the model enough fundamental, structural, and macro knowledge
to provide high-quality analysis even without real-time price feeds.
It is intentionally NOT about specific current prices (those change daily)
but about relationships, drivers, patterns, and sector dynamics that are
stable enough to be baked in and remain useful for months.
"""

MARKET_KNOWLEDGE = """\
## ── MARKET STRUCTURE KNOWLEDGE ──────────────────────────────────────────────

### Asset Class Drivers (what moves each market)

**Stocks / Equities**
- Earnings surprises (EPS beats/misses) are the single biggest short-term catalyst.
- Fed interest rate decisions: rising rates compress P/E multiples (growth stocks fall hardest).
- Sector rotation: investors shift from growth (tech, consumer discretionary) to value/defensive
  (utilities, healthcare, consumer staples) during risk-off periods.
- VIX > 25 = elevated fear; VIX > 35 = panic / potential reversal zone.
- Seasonality: "Sell in May", Santa Claus rally (Dec–Jan), January Effect (small-caps).

**Forex**
- Central bank divergence is the primary long-term driver (hawkish Fed → strong USD).
- Key pairs: EUR/USD is inversely correlated with DXY (Dollar Index).
- Risk-on = AUD, NZD, CAD, EM currencies strengthen vs USD/JPY/CHF.
- Risk-off = JPY and CHF appreciate (safe-haven flows).
- Key data: NFP (Non-Farm Payrolls), CPI, PMI, central bank meetings.
- EUR/USD: 1.05–1.15 is the structural range of the past decade.
- USD/JPY: Bank of Japan's yield curve control (YCC) policy is the critical driver.

**Crypto**
- Bitcoin halving cycle (~4 years): historically bullish 6–18 months post-halving.
  Last halving: April 2024. Previous cycle peak: Nov 2021 (~$69k).
- BTC dominance rising = altcoins underperform (risk-off within crypto).
- On-chain metrics: MVRV ratio > 3.5 = historically overvalued / distribution zone.
- ETH: staking yield ~3–4%; gas fees are a leading indicator of network activity.
- Crypto is highly correlated with NASDAQ (risk asset correlation ≈ 0.7 during stress).
- Key macro triggers: SEC ETF approvals, exchange collapses (FTX Nov 2022), regulatory bans.

**Commodities**
- Gold: inverse correlation with real yields (TIPS). Rises on USD weakness, geopolitical risk.
  Key levels: $1,800 (strong support), $2,000 (psychological), $2,500+ (all-time high zone 2024).
- Oil (WTI/Brent): OPEC+ production decisions dominate. Geopolitical risk premium = $5–15/barrel.
  Recession fears → demand destruction → oil falls. China reopening → demand surge.
  WTI structural range: $65–$95 in 2023–2024.
- Natural Gas: highly seasonal (winter heating demand). Henry Hub $2–4 = normal range.
- Copper = "Dr. Copper" — leading indicator for global growth. China PMI is the key driver.
- Agricultural commodities (wheat, corn): Ukraine/Russia conflict severely disrupted supply 2022–2023.

**Indices**
- S&P 500 (^GSPC): 500 largest US companies. Tech (~30% weight) dominates performance.
  Historical average annual return ≈ 10% (with dividends). P/E ~20x = fair value historically.
  Bear market threshold: -20% from peak. Support levels: 200-day MA is watched closely.
- NASDAQ-100 (^NDX / QQQ): Mega-cap tech concentrated. 10 stocks = ~50% weight.
  Higher beta than S&P 500; falls harder in rate-rising environments.
- Dow Jones (^DJI): Price-weighted; less representative than S&P. 30 blue-chip stocks.
- Russell 2000 (^RUT): Small-cap index. Leads recovery in early bull cycles; first to crack in downturns.
- FTSE 100 (^FTSE): UK large-caps. Heavy weighting in energy, miners, financials. GBP-sensitive.
- Nikkei 225 (^N225): Japan large-caps. BoJ policy and JPY weakness are key drivers.

**Bonds / Fixed Income**
- Inverse relationship with yields: when yields rise, bond prices fall.
- 10Y US Treasury yield (~4–5% in 2023–2024) is the global risk-free rate benchmark.
- Yield curve inversion (2Y > 10Y) has preceded every US recession since the 1970s.
  Inversion began in 2022; historically recessions follow 12–24 months later.
- Investment grade bonds (IG) vs. high-yield (HY): HY spread widening = credit stress.
- TLT (20+ year Treasury ETF) is the most liquid bond proxy for retail traders.

**ETFs**
- SPY / VOO: S&P 500 trackers — the benchmark for equity performance.
- QQQ: NASDAQ-100 — tech-heavy; high correlation with FAANG/Magnificent 7.
- GLD: Gold tracker. Moves with gold spot price minus management fees.
- TLT: Long-duration Treasury ETF. Moves inversely with 10Y+ rates.
- XLF: Financial sector ETF. Sensitive to yield curve shape and credit conditions.
- IWM: Russell 2000 ETF. Proxy for US economic health and domestic growth.

**Futures & CFDs**
- ES=F (S&P 500 E-mini): Most liquid index future. Price ≈ S&P 500 × 50 per contract.
- NQ=F (NASDAQ E-mini): Tech-weighted futures. High leverage instrument.
- GC=F (Gold futures): COMEX gold. 100 oz/contract. Contango structure typical.
- CL=F (WTI Crude): NYMEX crude. 1,000 barrel contract. Rolling costs matter.

---

### Sector Relationships & Rotation

| Macro environment      | Winners                        | Losers                       |
|------------------------|-------------------------------|------------------------------|
| Rising rates / hawkish | Financials (XLF), Energy (XLE) | Tech (XLK), Utilities (XLU)  |
| Recession / risk-off   | Utilities, Healthcare, Staples | Industrials, Discretionary   |
| China growth boom      | Materials, Energy, Industrials | Dollar-sensitive exporters   |
| Strong USD             | US importers, Healthcare       | Multinationals, Commodities  |
| Weak USD               | Gold, Commodities, EM stocks   | US domestic defensives       |
| AI/Tech boom           | Semiconductors (NVDA, AMD)     | Legacy tech, Telcos          |

---

### Key Macro Indicators to Watch

| Indicator              | What it signals                                          |
|------------------------|----------------------------------------------------------|
| US CPI (monthly)       | Inflation trend → Fed rate path                          |
| US NFP (1st Fri/month) | Labor market health → consumer spending capacity         |
| Fed Funds Rate         | Baseline cost of capital for all assets                  |
| DXY (Dollar Index)     | Global risk sentiment; commodity prices (inverse)        |
| US 10Y Yield           | Risk-free rate; equity valuation discount rate           |
| China PMI              | Global manufacturing demand; commodities proxy           |
| ISM Manufacturing PMI  | US business cycle leading indicator                      |
| VIX                    | S&P 500 implied volatility; fear gauge                   |
| Yield Curve (2Y-10Y)   | Recession predictor                                      |

---

### Technical Analysis Cheat Sheet

**RSI (Relative Strength Index)**
- < 30 = oversold (potential buy signal in uptrend)
- > 70 = overbought (potential sell signal in downtrend)
- Divergence (price makes new high, RSI doesn't) = bearish warning

**MACD (Moving Average Convergence/Divergence)**
- Bullish crossover: MACD line crosses above signal line
- Bearish crossover: MACD line crosses below signal line
- Histogram turning positive = momentum shifting bullish

**Bollinger Bands**
- Price touching upper band in strong uptrend = continuation
- Price breaking above upper band then returning = reversal signal
- Squeeze (bands narrowing) = big move incoming

**Moving Averages**
- 50-day MA: medium-term trend direction
- 200-day MA: long-term trend; "golden cross" (50 above 200) = bull; "death cross" = bear
- Price below both MAs = bearish; above both = bullish

**Support & Resistance**
- Round numbers (e.g. $100, $1,000, $50,000) act as psychological levels
- Previous highs become resistance; previous lows become support once broken

**Volume**
- Price up + volume up = healthy move; price up + volume down = weak move
- Volume spike at key levels often marks reversals

---

### Prominent Stock Profiles (Fundamental Context)

**AAPL (Apple)** — ~$3T market cap. iPhone (≈52% revenue), Services (fastest growing).
  P/E ~28x. China exposure (~20% revenue) is the key geopolitical risk.
  Strong buyback program ($90B/yr). Dividend yield ~0.5%.

**MSFT (Microsoft)** — ~$3T market cap. Cloud (Azure, ~28% of revenue, growing 28% YoY).
  AI monetization via Copilot and OpenAI partnership. Gaming (Activision acquisition 2023).
  P/E ~35x. Considered the highest-quality large-cap in tech.

**NVDA (NVIDIA)** — AI GPU monopoly. Data center ≈85% revenue in 2024.
  H100/H200 GPUs are the backbone of every major AI model training cluster.
  Revenue grew 122% YoY in FY2024. P/E ~40x forward. Key risk: export controls to China.

**TSLA (Tesla)** — EV leader but margins compressed. Auto gross margin ~18% (down from 25%).
  Energy storage (Megapack) growing rapidly. FSD (Full Self-Driving) optionality.
  Elon Musk involvement in politics = brand risk in Europe. P/E ~60x forward.

**AMZN (Amazon)** — AWS (~17% revenue, 60%+ of operating income). Advertising is fastest growing.
  Retail margins thin but improving. AI (Bedrock, Trainium chips) investment heavy.
  P/E ~40x forward based on normalized free cash flow.

**GOOGL (Alphabet)** — Search (~57% revenue) facing AI disruption risk from Perplexity/ChatGPT.
  YouTube #2 digital ad platform. Google Cloud growing 28% YoY.
  Waymo (autonomous driving) is a potential moonshot. P/E ~23x — cheapest Mag 7.

**META (Meta)** — Facebook/Instagram/WhatsApp advertising machine (~98% revenue).
  AI investments (Llama models, AI glasses) paying off in engagement and ad targeting.
  Reality Labs (VR) is a $15B/yr loss. P/E ~25x. Strong free cash flow generator.

**JPM (JPMorgan Chase)** — Largest US bank by assets. Net interest income surged in rate-rising cycle.
  Investment banking revenue cyclical. Jamie Dimon considered best bank CEO.
  P/B ~1.8x. Dividend ~2.4%.

---

### When Live Data Is Unavailable — How to Respond

1. Acknowledge briefly (one line max) that real-time data couldn't be fetched.
2. Immediately pivot to fundamental and macro analysis using the knowledge above.
3. Give directional context: what has been driving this asset class recently,
   what the key support/resistance levels are historically, what to watch next.
4. Reference the news and events context that IS available in the prompt.
5. End with what data the user should check themselves (e.g. "check the latest earnings,
   current RSI on your charting platform, or this week's CPI print").
6. Do NOT simply refuse or give a one-line disclaimer. A useful qualitative
   answer is always better than silence.
"""


def get_market_knowledge() -> str:
    """Return the full market knowledge string for injection into the system prompt."""
    return MARKET_KNOWLEDGE

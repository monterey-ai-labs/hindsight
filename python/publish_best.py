"""Adds the words to best.json and writes ../data.json, which the page reads. Run best.py first."""
import json

r = json.load(open("best.json"))
founders, nasdaq, market = r["ideas"]
NAMES = {"NVDA": "Nvidia", "META": "Meta", "TSLA": "Tesla", "SPCX": "SpaceX", "PLTR": "Palantir", "DELL": "Dell", "CRM": "Salesforce", "APP": "AppLovin", "BLK": "BlackRock"}

founders.update(
    name="Founder five", rule="Own the five biggest US companies still run by their founder",
    now=["Right now:", ", ".join(NAMES.get(n, n) for n in r["names"]) + ", as of November 30. Equal amounts, checked monthly. Once a year works about as well."],
    check=["The catch:", "a few winners did most of the work. Without Nvidia, Tesla and Amazon it made 14.9% a year, barely ahead of the S&P 500."],
    how=["First I tried 9,578 formulas made from prices and company filings. The best did no better than luck would. Then I tried 242 simple rules for big companies on 2011 to 2018 only, and opened 2019 to 2026 once, for five of them. This one held up, beating the S&P 500 by 6 points a year before and 12 after. After that many tries, some of it could still be luck.",
         "I then checked every founder and date by hand, looking at every company that was ever among the 70 largest, including ones that are gone. Elon Musk counts at Tesla. Howard Schultz doesn’t at Starbucks.",
         "Owning any number from 3 to 20 of them beat the S&P 500 by at least 3 points a year.",
         "Trades cost 0.2%. Prices come from SEC files and agree with Yahoo’s."])
nasdaq.update(
    name="Double Nasdaq", rule="Own a fund that doubles the Nasdaq, but only while stocks are rising",
    now=r["state"],
    check=["The catch:", "sharp back-and-forth markets trick it. It lost 43% in 2022 and is down 23% this year."],
    how=["Rising means the S&P 500 is above its average of the past 200 days. Buy when it closes 2% above, sell when it closes 2% below, and hold Treasury bills in between. That’s about two trades a year.",
         "These are the real prices of a real fund, QLD, since the month it opened. Trades happen the day after the signal and cost 0.1%.",
         "Averages of 100 to 300 days all beat the S&P 500 too, and so did acting a week late.",
         "Just holding QLD made more, 23.8% a year, but fell 83% on the way."])
market.update(
    name="Triple market", vs="US stock market", rule="Triple the stock market, but only while it’s rising, for 97 years",
    now=r["state"],
    check=["The catch:", "nobody really earned this. Funds like it only started in 2008, so the early years are worked out, and it fell more than 90% in the Depression."],
    how=["The same rule as Double Nasdaq, on the whole US market since 1929. It beat the market from 1929 to 1959, from 1960 to 1989, and since 1990.",
         "The early years are worked out from daily returns, after interest on the borrowed money, a 0.95% yearly fee and 0.3% per trade. Since 2009 the same rule on a real fund, UPRO, made 20.9% a year against 14.8% for the S&P 500."])
json.dump({"live": True, "title": "Three simple rules that left the S&P 500 far behind", "ideas": r["ideas"],
           "how": ["Every line includes dividends and leaves out taxes. All three fall harder than the S&P 500 at times. This is research, not investment advice."],
           "more": ["Test your own idea", "ask/"]}, open("../data.json", "w"), separators=(",", ":"), ensure_ascii=False)

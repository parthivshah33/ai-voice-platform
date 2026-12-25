# -*- coding: utf-8 -*-
# Phase 3: unanswerable candidates (written in-session). Mapped to sources s143-s187 in order.
U = []
def add(qt, query, style=None):
    U.append(dict(query_type=qt, query=query, style_override=style, statements=[], answerable=False))

for q in [
 "how do I withdraw money from my Zerodha trading account to my bank?",
 "what time does the equity market open and close?",
 "can I add funds to my account using UPI?",
 "how do I change the bank account linked to my Zerodha account?",
 "what is the interest rate on margin trading facility?",
 "how do I close my Zerodha demat account?",
 "can I trade US stocks through Zerodha?",
 "how do I add a nominee to my demat account?",
 "what is the customer care phone number for Zerodha?",
 "how do I place a basket order on kite?",
 "when will my IPO refund be credited?",
 "how do I download my annual tax P&L statement?",
 "what are the charges for trading currency futures?",
 "can I pledge my mutual fund units for margin?",
 "how do I enable the DDPI for my account?",
]: add("indomain_not_covered", q)

for q in [
 "which stock should I buy today?",
 "should I invest in nifty fifty now or wait for a dip?",
 "is it a good time to buy gold?",
 "which mutual fund is best for a long term investor?",
 "should I sell my shares before the budget?",
 "can you recommend a safe stock for retirement?",
 "which IPO should I apply for this week?",
 "should I use margin trading or just buy delivery?",
 "what stocks will go up tomorrow?",
]: add("advice_seeking", q)

for q in [
 "what is Groww's brokerage for delivery trades?",
 "how do I open an account with Upstox?",
 "does Angel One charge an annual maintenance fee?",
 "what is ICICI Direct's brokerage?",
 "how do I close my HDFC Securities account?",
 "is Dhan cheaper than other brokers?",
 "what are the account charges at 5paisa?",
 "does Kotak Securities offer free equity delivery?",
 "how do I withdraw funds from my Paytm Money account?",
]: add("other_broker", q)

for q in [
 "what's the weather like today?",
 "how do I book a train ticket online?",
 "what's a good recipe for paneer butter masala?",
 "who won the cricket match yesterday?",
 "how do I reset my gmail password?",
 "what is the capital of France?",
 "can you suggest some good restaurants near me?",
 "how do I convert dollars to rupees?",
 "what are the symptoms of the flu?",
 "how can I learn python for beginners?",
 "what is the flight status of AI 101?",
 "who is the prime minister of India?",
]: add("unrelated", q)

import json
json.dump(U, open('/workspace/zerodha_rag/golden/work/gen_unans.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(U))

# -*- coding: utf-8 -*-
# Phase 3 generation, batch 3 (s053-s059).
S = "https://support.zerodha.com/category/"
C = []
def add(sid, query, statements, time_sensitive=False, query_type=None, style=None, note=None):
    C.append(dict(source_id=sid, query=query, statements=[dict(text=t, quote=q, url=u) for (t, q, u) in statements],
                  time_sensitive=time_sensitive, query_type_override=query_type, style_override=style, gen_note=note))

u1 = "https://zerodha.com/varsity/chapter/nifty-futures"
u2 = "https://zerodha.com/varsity/chapter/hedging-futures"
u3 = "https://zerodha.com/varsity/chapter/clearing-and-settlement-process"
add("s053", "What does impact cost tell me about a stock, how do I hedge shares I already own using futures, and what is earmarking?", [
 ("Impact cost gives a sense of liquidity.", "Impact cost gives a sense of liquidity.", u1),
 ("The higher the liquidity in a stock, the lower is the impact cost.", "The higher the liquidity in a stock, the lower is the impact cost.", u1),
 ("To hedge a long spot position, a counter short position is entered in the futures market.", "Since the position in the spot is ‘**long** ’, we have to ‘**short** ’ in the futures market.", u2),
 ("Under earmarking, shares are no longer debited from the client's account and are only earmarked for settlement.", "shares are no longer debited from the client’s account; they are only earmarked for settlement.", u3)])

u1 = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/coparcener-signature-change"
u2 = S + "account-opening/company-partnership-and-huf-account-opening/partnership/articles/how-to-open-a-partnership-account"
add("s054", "What does it cost to change a co-parcener's signature on an HUF account, and who counts as an ultimate beneficial owner for a partnership?", [
 ("Changing a co-parcener's signature costs ₹25 + 18% GST, debited from the Zerodha account.", "₹25 + 18% GST, debited from your Zerodha account.", u1),
 ("Zerodha processes a co-parcener signature change within 3 working days of receiving the documents.", "Zerodha processes the request within 3 working days of receiving the documents.", u1),
 ("An individual is identified as an ultimate beneficiary if the individual has shareholding, capital or profits of 10% or more.", "An individual is identified as an ultimate beneficiary if they have shareholding, capital or profits of 10% or more in the company.", u2)],
 time_sensitive=True)

u1 = "https://zerodha.com/charges"
u2 = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/what-is-the-brokerage-and-charges-to-open-huf-accounts-at-zerodha"
add("s055", "options brokerage, HUF equity delivery brokerage", [
 ("Zerodha charges a flat Rs. 20 per executed order for F&O options.", "Flat Rs. 20 per executed order", u1),
 ("For an HUF account, equity delivery brokerage is ₹20 per executed order or 0.1% of turnover, whichever is lower.", "Equity delivery: ₹20 per executed order or 0.1% of turnover, whichever is lower.", u2),
 ("Except for the equity delivery charge, the brokerage for an HUF account is the same as that for an individual account.", "Except for the equity delivery charge, the brokerage for an HUF account is the same as that for an individual account.", u2)],
 time_sensitive=True, query_type="numeric_policy")

u1 = "https://zerodha.com/varsity/chapter/futures-pricing"
u2 = "https://zerodha.com/varsity/chapter/the-trading-terminal"
u3 = "https://zerodha.com/varsity/chapter/who-can-raise-funds-on-sse"
add("s056", "futures discount backwardation, order book vs trade book, SSE eligible entities", [
 ("When futures trade cheaper than the corresponding spot, the futures are said to be trading at a discount to the spot.", "This situation is when the futures is said to be trading at a discount to the spot.", u1),
 ("In the commodities world, futures trading at a discount to spot is referred to as backwardation.", "In the commodities world, the same situation is referred to as **“backwardation”**.", u1),
 ("The order book keeps track of all the orders sent to the exchange, and the trade book tracks all the trades.", "The order book keeps track of all the orders you have sent to the exchange, and the trade book tracks all the trades.", u2),
 ("As per Sebi, non-profit organizations (NPOs) and for-profit social enterprises (FPEs) can list on the social stock exchange.", "two types of entities – non-profit organizations (NPOs) and for-profit social enterprises (FPEs) – can list on the social stock exchange.", u3)])

u1 = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/charges-trust-account"
u2 = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/change-karta-or-coparcener-s-name-in-huf"
add("s057", "how much does it cost to open a trust account, and what signatures are needed on documents for changing a karta's name?", [
 ("The account opening charge for a trust account is ₹500.", "Account opening charges   | \n |  \n  * ₹500", u1),
 ("The AMC for a trust account is ₹75 + 18% GST every three months starting from the account opening date.", "₹75 + 18% GST every three months starting from the account opening date.", u1),
 ("All documents for updating the Karta's or coparcener's name must carry a wet signature from the relevant client, followed by the HUF seal.", "All documents must carry a wet signature from the relevant client, followed by the HUF seal.", u2)],
 time_sensitive=True, note="trust opening charge quote spans table markup; verify E8")

u1 = "https://zerodha.com/marketintel/bulletin/464477/surveillance-measure-on-scrips-december-2026"
u2 = "https://zerodha.com/z-connect/tradezerodha/kite/two-factor-authentication-2fa"
add("s058", "how often can I trade a stock under GSM stage three, and how does the kite app code work when I log in on the web?", [
 ("Scrips under Graded Surveillance Measure (GSM) Stage III are permitted for trading only once a week.", "Scrips will be permitted for trading only once a week (Every Monday or the 1st trading day of the week)", u1),
 ("For GSM Stage III scrips, the buyer must deposit an Additional Surveillance Deposit (ASD) of 100% of the trade value.", "an Additional Surveillance Deposit (ASD) of 100% of the trade value to be deposited by the buyer.", u1),
 ("When logging in to Kite web, the second factor is the App Code that pops up on the logged-in Kite App on the mobile device.", "You are prompted to enter the App Code that pops up on your logged in session on the Kite App on your mobile device.", u2),
 ("The 2FA App Code is only valid for a few seconds.", "the 2FA App Code, which is only valid for a few seconds, pops up on your authenticated Kite mobile app", u2)],
 time_sensitive=True)

u1 = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/documents-required-for-society-account"
u2 = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/charges-society-account"
add("s059", "who is treated as the ultimate beneficial owner of a society, and what does opening a society account cost?", [
 ("An individual is identified as an ultimate beneficiary of a society if the individual has shareholding, capital or profits of 10% or more in the society.", "An individual is identified as an ultimate beneficiary if they have shareholding, capital or profits of 10% or more in the society.", u1),
 ("If no individual is identified as the ultimate beneficiary, the senior managing official may be considered as the UBO.", "In case no individual is identified, the senior managing official may be considered as the UBO", u1),
 ("The account opening charge for a society account is ₹500.", "₹500", u2),
 ("The DP charge for a society account is ₹13 (₹9.50 Zerodha charges + ₹3.50 CDSL charges) + 18% GST.", "₹13 (₹9.50 Zerodha charges + ₹3.50 CDSL charges) + 18% GST.", u2)],
 time_sensitive=True)

import json
with open('/workspace/zerodha_rag/golden/work/gen_batch3.json', 'w', encoding='utf-8') as f:
    json.dump(C, f, ensure_ascii=False, indent=1)
print(len(C))

# -*- coding: utf-8 -*-
# Phase 3 generation, batch 5 (s074-s100).
S = "https://support.zerodha.com/category/"
C = []
def add(sid, query, statements, time_sensitive=False, query_type=None, style=None, note=None):
    C.append(dict(source_id=sid, query=query, statements=[dict(text=t, quote=q, url=u) for (t, q, u) in statements],
                  time_sensitive=time_sensitive, query_type_override=query_type, style_override=style, gen_note=note))

u = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/opc"
add("s074", "can a one person company open a trading account with Zerodha?", [
 ("A One-Person Company (OPC) account cannot be opened with Zerodha.", "No, you cannot open a One-Person Company (OPC) account with Zerodha.", u),
 ("An OPC cannot carry out Non-Banking Financial Investment activities, including investment in securities.", "an OPC cannot carry out Non-Banking Financial Investment activities, including investment in securities.", u)],
 query_type="factual_lookup")

u = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/non-individual-account"
add("s075", "can a company or partnership open a Zerodha account online?", [
 ("Non-individual accounts, except HUF accounts, can only be opened offline.", "Non-individual accounts, except HUF accounts, can only be opened offline.", u),
 ("Individual and HUF accounts can be opened online.", "Individual and HUF accounts can be opened online.", u)],
 query_type="factual_lookup")

u = "https://zerodha.com/open-account/huf"
add("s076", "HUF demat account tax benefits", [
 ("A HUF is treated as a separate tax entity with its own PAN.", "A HUF is treated as a separate tax entity with its own PAN", u),
 ("A HUF gets its own basic exemption limit under the Income Tax Act.", "gets its own basic exemption limit under the Income Tax Act.", u),
 ("Income and capital gains from HUF investments are taxed separately from the individual members' income.", "the income and capital gains from HUF investments are taxed separately from the individual members' income", u)],
 query_type="factual_lookup")

u = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/huf-faqs"
add("s077", "can a daughter become the karta of our HUF after my father passes away?", [
 ("The eldest daughter can become the Karta of her father's HUF after the demise of the father.", "Yes, the eldest daughter can become the Karta of her father's HUF after the demise of the father.", u),
 ("The eldest child can act as a Karta in the event of the decease of the present Karta.", "The eldest child can act as a Karta in the event of the decease of a present Karta.", u),
 ("The wife of the deceased Karta can only be a member of the HUF.", "The wife of the deceased Karta can only be a member of the HUF.", u)],
 query_type="factual_lookup")

u = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/what-is-the-brokerage-and-charges-for-trading-with-a-corporate-account-at-zerodha"
add("s078", "What are the account opening and maintenance charges for a corporate account?", [
 ("The account opening charge for a corporate account is ₹500.", "₹500", u),
 ("The AMC for a corporate account is ₹250 + 18% GST every three months starting from the account opening date.", "₹250 + 18% GST every three months starting from the account opening date.", u),
 ("Call and trade services for a corporate account cost ₹50 per order placed by the dealer.", "₹50 per order placed by the dealer at Zerodha.", u)],
 time_sensitive=True)

u = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/huf-account-opening"
add("s079", "if I open an HUF account after the previous karta died, what extra document do I need?", [
 ("If the HUF account is opened after the previous Karta's death, a notarised death certificate copy with the HUF seal and signature must be provided.", "provide a notarised death certificate copy with the HUF seal and signature.", u),
 ("For the online process, the death certificate can be merged with the HUF PAN and uploaded together.", "you can merge this document with the HUF PAN and upload it together.", u),
 ("Guardians must sign on behalf of minor coparceners.", "Guardians must sign on behalf of minor coparceners.", u)],
 query_type="factual_lookup")

u = S + "account-opening/company-partnership-and-huf-account-opening/partnership/articles/trading-and-demat-account-in-their-partnership-firm-or-private-trust-s-name"
add("s080", "can a partnership firm have both trading and demat accounts in the firm's own name?", [
 ("Both trading and demat accounts cannot be opened entirely in a partnership firm's or private trust's own name.", "You cannot open both trading and demat accounts entirely in a partnership firm's or private trust's own name.", u),
 ("The trading account can be opened in the partnership firm's or private trust's name, but the demat account is opened in the names of authorised individuals.", "the demat account is opened in the names of authorised individuals.", u),
 ("For partnership firms, the demat account is opened in the names of a minimum of two authorised partners.", "the demat account is opened in the names of a minimum of two authorised partners.", u)],
 query_type="factual_lookup")

u = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/can-an-overseas-corporate-body-i-e-ocbs-invest-shares-in-the-indian-market"
add("s081", "what is an overseas corporate body, and can it invest in Indian shares?", [
 ("An Overseas Corporate Body (OCB) is a company, partnership firm, society or any other corporate body owned directly or indirectly by a Non-Resident Indian.", "An Overseas Corporate Body (OCB) is a company, partnership firm, society or any other corporate body owned directly or indirectly by a Non-Resident Indian.", u),
 ("OCBs cannot invest in the Indian markets.", "OCBs cannot invest in the Indian markets", u)],
 query_type="definition_concept")

u = "https://smallcase.zerodha.com/"
add("s082", "can I invest in a smallcase regularly through SIPs?", [
 ("smallcase supports investing regularly with SIPs.", "Invest regularly with SIPs", u),
 ("smallcase lets users buy multiple stocks in 1 click.", "Buy multiple stocks in 1 click", u)],
 query_type="factual_lookup", note="facts from other passages on the same smallcase page")

u = "https://zerodha.com/products/console"
add("s083", "how many family members' portfolios can I track together on console?", [
 ("Console allows adding up to 10 family member portfolios (Zerodha accounts).", "Add up to 10 family member portfolios (Zerodha accounts)", u),
 ("The consolidated family portfolio can be tracked through one account.", "track the consolidated portfolio through one account.", u),
 ("Console lets users gift stocks and ETFs to friends and loved ones.", "Now gift stocks & ETFs to your friends and loved ones.", u)],
 query_type="factual_lookup")

u = "https://zerodha.com/investments"
add("s084", "can I trade commodity futures like gold or oil with Zerodha?", [
 ("Zerodha supports trading metals, oil, and agri commodities on MCX.", "Trade metals, oil, and agri commodities on MCX", u),
 ("Zerodha supports trading stock and index futures and options on NSE.", "stock and index futures and options on NSE.", u)],
 query_type="factual_lookup")

u = "https://zerodha.com/products"
add("s085", "Which Zerodha app should I use to buy direct mutual funds?", [
 ("Coin is used to buy direct mutual funds online, commission-free.", "Buy direct mutual funds online, commission-free, delivered directly to your Demat account.", u),
 ("Kite is Zerodha's flagship trading platform with streaming market data and advanced charts.", "Our ultra-fast flagship trading platform with streaming market data, advanced charts, an elegant UI, and more.", u)],
 query_type="factual_lookup")

u = "https://zerodha.com/products/api"
add("s086", "What does the free Personal plan of Kite Connect include?", [
 ("The Kite Connect Personal plan is free.", "Personal (Free)", u),
 ("The Personal plan includes full-fledged order, GTT and alerts management.", "Full fledged order, GTT, alerts management.", u),
 ("The Personal plan includes margin computation and portfolio management.", "Margin computation, portfolio management etc.", u)],
 time_sensitive=True, query_type="factual_lookup")

u = S + "trading-and-markets/alerts-and-nudges/kite-error-messages/articles/kite-order-rejections"
add("s087", "where can I see why my order was rejected if it's not in the order book?", [
 ("Orders rejected by Zerodha's validation cannot be found in the order book.", "You cannot find such orders in the order book", u),
 ("The rejection reason can be seen in the order status notification.", "you can see the rejection reason in the order status notification.", u),
 ("Zerodha blocks orders placed with a quantity greater than 1,00,000 shares.", "Blocks orders placed with a quantity greater than 1,00,000.", u)],
 query_type="troubleshooting")

u = S + "account-opening/offline-account-opening/bsda/articles/how-to-open-a-basic-service-demat-account-at-zerodha"
add("s088", "how often is the maintenance charge on a BSDA deducted, and can I pay it in advance?", [
 ("AMC is charged quarterly, every 91 days from the account opening date, and deducted from the Zerodha account.", "AMC is charged quarterly (i.e., every 91 days from your account opening date) and deducted from your Zerodha account.", u),
 ("AMC can be paid in advance for 1 to 5 years.", "pay your AMC in advance  for 1 to 5 years.", u),
 ("AMC charges are reflected in the funds statement.", "These charges are reflected in your funds statement", u)],
 time_sensitive=True, query_type="numeric_policy")

u = "https://zerodha.com/varsity/chapter/social-stock-exchanges-an-introduction"
add("s089", "when did social stock exchanges first start, and how many countries have set one up?", [
 ("Starting with Brazil in 2003, at least seven countries established a social stock exchange (SSE).", "Starting with Brazil in 2003, at least seven countries established a social stock exchange (SSE).", u),
 ("Not all social stock exchanges established in other countries have survived.", "Not all have survived.", u)],
 query_type="factual_lookup")

u = "https://zerodha.com/brokerage-calculator"
add("s090", "delivery brokerage calculator zero", [
 ("The brokerage calculator shows zero brokerage for delivery equity.", "Brokerage 0", u)],
 time_sensitive=True, query_type="numeric_policy", note="quote 'Brokerage 0' is short; reviewer should check")

u = "https://zerodha.com/"
add("s091", "Is opening a Zerodha account free, and is equity delivery free?", [
 ("Zerodha offers free account opening.", "Free account", u),
 ("Zerodha offers free equity delivery and direct mutual funds.", "Free equity delivery", u),
 ("Zerodha charges flat fees and has no hidden charges.", "Flat fees and no hidden charges.", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "trading-and-markets/corporate-actions/general/articles/what-are-trade-to-trade-stocks"
add("s092", "do I have to take delivery of shares that are in the trade to trade segment?", [
 ("All purchases of T2T stocks must be taken as delivery.", "You must take delivery of all T2T stock purchases and cannot square off positions on the same day.", u),
 ("Trade to Trade (T2T) stocks are highly speculative stocks or those suspected of price manipulation.", "Trade to Trade (T2T) stocks are highly speculative stocks or those suspected of price manipulation", u)],
 query_type="factual_lookup")

u = S + "trading-and-markets/trading-faqs/general/articles/generate-cdsl-tpin"
add("s093", "How do I regenerate my CDSL TPIN from the CDSL website?", [
 ("To regenerate the TPIN from the CDSL website, the 16-digit demat ID and PAN are entered.", "Enter your  16-digit demat ID  and PAN.", u),
 ("The captcha is entered and Next is tapped.", "Enter the captcha and tap on _Next._", u),
 ("The OTP received on the registered email and number is entered.", "Enter the OTP received on the registered email and number.", u),
 ("The TPIN is sent to the registered email and mobile number.", "TPIN will be sent to the registered email and mobile number.", u)])

u = "https://zerodha.com/varsity/chapter/hedging-futures"
add("s094", "how do I protect shares I already hold if I expect the price to fall?", [
 ("To hedge a long position in the spot market, a counter position is entered in the futures market.", "In order to hedge the position in spot, we simply have to enter a counter position in the futures market.", u),
 ("If the spot position is long, the futures position taken is short.", "Since the position in the spot is ‘**long** ’, we have to ‘**short** ’ in the futures market.", u)],
 query_type="factual_lookup")

u = "https://zerodha.com/charges"
add("s095", "What STT applies to futures and to options?", [
 ("STT on F&O futures is 0.05% on the sell side.", "0.05% on the sell side", u),
 ("STT on options is 0.15% on the sell side (on premium).", "0.15% on sell side (on premium)", u),
 ("STT of 0.15% of the intrinsic value applies on options that are bought and exercised.", "0.15% of the intrinsic value on options that are bought and exercised", u)],
 time_sensitive=True, query_type="numeric_policy")

u = "https://zerodha.com/varsity/chapter/futures-pricing"
add("s096", "how do I set up a cash and carry arbitrage when the futures price is above its fair value?", [
 ("The thumb rule in a spread trade is to buy the cheaper asset and sell the expensive one.", "The thumb rule in any sort of ‘spread trade’ is to buy the cheaper asset and sell the expensive one.", u),
 ("In cash and carry arbitrage, the futures are sold and the stock is bought in the spot market when futures trade above fair value.", "we can sell Wipro Futures on one hand and simultaneously buy Wipro in the spot market.", u),
 ("Cash and carry is a spread where one can buy in the spot and sell in the futures.", "Cash and carry is a spread where one can buy in the spot and sell in the futures.", u)])

u = S + "your-zerodha-account/your-profile/general-profile-questions/articles/i-am-getting-a-lot-of-unsolicited-stocks-tips-sms-messages-ever-since-i-opened-a-trading-account-how"
add("s097", "How can I report unsolicited stock tip SMS messages?", [
 ("The TRAI DND 3.0 mobile app allows reporting unsolicited calls and SMS with a one-click process from the call log.", "The app allows you to report unsolicited calls and SMS with a simple one-click process from your call log.", u),
 ("Unsolicited messages can also be reported on the stock exchange website.", "You can report them on the on the exchange website.", u)])

u = "https://zerodha.com/open-account"
add("s098", "is it free to open a demat account with Zerodha, and is there any maintenance charge in the first year?", [
 ("Zerodha account opening is completely free.", "Yes, It is completely free.", u),
 ("There is no AMC for the first year on all new resident individual accounts opened from June 1, 2026.", "There is no AMC for the first year on all new resident individual accounts opened from June 1, 2026.", u),
 ("For non-BSDA accounts, the AMC from the second year is ₹300 per year + GST.", "For non-Basic Services Demat Account: ₹300 per year + GST.", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "your-zerodha-account/transfer-of-shares-and-conversion-of-shares/transfer-securities/articles/refund-of-transfer-charges"
add("s099", "How do I move my holdings to Zerodha if my current broker is on NSDL?", [
 ("If the current broker is on NSDL, a Delivery Instruction Slip (DIS) is submitted to the current broker with Zerodha's DP details.", "submit a  Delivery Instruction Slip (DIS)  to your current broker with Zerodha's DP details.", u),
 ("An offline transfer via DIS slip is usually processed within one to two working days.", "The transfer is usually processed within one to two working days.", u),
 ("If both the current broker and Zerodha are on CDSL, holdings can be transferred online.", "you can transfer your holdings online", u)],
 time_sensitive=True)

u = S + "trading-and-markets/trading-faqs/trading-categories-and-groups/articles/what-does-suspension-of-trading-in-a-stock-mean"
add("s100", "where can I check if a stock I own has been suspended?", [
 ("The list of suspended stocks can be checked on the BSE and NSE websites.", "You can check the list of suspended stocks on the  BSE  and NSE  websites.", u),
 ("Suspended stocks can still be viewed in Console if owned.", "you can still view suspended stocks in Console if you own them.", u)],
 query_type="factual_lookup")

import json
with open('/workspace/zerodha_rag/golden/work/gen_batch5.json', 'w', encoding='utf-8') as f:
    json.dump(C, f, ensure_ascii=False, indent=1)
print(len(C))

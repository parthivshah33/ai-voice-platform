# -*- coding: utf-8 -*-
# Phase 3 generation, batch 6 (s101-s126).
S = "https://support.zerodha.com/category/"
C = []
def add(sid, query, statements, time_sensitive=False, query_type=None, style=None, note=None):
    C.append(dict(source_id=sid, query=query, statements=[dict(text=t, quote=q, url=u) for (t, q, u) in statements],
                  time_sensitive=time_sensitive, query_type_override=query_type, style_override=style, gen_note=note))

u = S + "trading-and-markets/charts-and-orders/gtt/articles/why-was-my-sell-gtt-order-rejected"
add("s101", "How do I authorise holdings for a sell GTT, and how long does the authorisation last?", [
 ("Sell GTT orders need to be pre-authorised using CDSL TPIN if the trading account was opened without submitting the physical POA or DDPI.", "You need to pre-authorise sell GTT orders using  CDSL TPIN", u),
 ("CDSL TPIN authorisations are valid for only one day.", "The authorisations are valid for only one day", u),
 ("A fresh authorisation must be made every trading day after 7 AM.", "you must make a fresh authorisation every trading day after 7 AM", u)],
 time_sensitive=True)

u = S + "console/ledger/articles/interest-charges"
add("s102", "What interest is charged if I do not keep enough cash margin for F&O positions?", [
 ("For F&O positions, 50% of the margin must be maintained in cash or cash-equivalent collateral.", "you must maintain 50% of the margin in cash or cash-equivalent collateral", u),
 ("Zerodha levies interest of 0.035% per day or 12.775% per annum on the cash margin shortfall.", "Zerodha will levy interest of 0.035% per day (₹35 per lakh) or 12.775% per annum on your shortfall", u),
 ("An 18% GST is levied on the interest charged on the cash margin shortfall.", "An 18% GST is levied on this charge", u)],
 time_sensitive=True, query_type="numeric_policy")

u = "https://zerodha.com/varsity/chapter/the-trading-terminal"
add("s103", "How can I change the price of an order that is still pending?", [
 ("The order book can be reached by clicking the Orders tab.", "You can navigate to the order book by clicking the Orders tab.", u),
 ("Hovering over pending orders shows the option to modify or cancel the order.", "If you hover over the pending orders, you can find the option to modify or cancel the order.", u),
 ("Clicking modify invokes the order form, where the desired changes can be made.", "By clicking ‘modify,’ the order form will be invoked, and you can make the desired changes to the order.", u)])

u = "https://zerodha.com/products/kite"
add("s104", "How can I apply for an IPO online?", [
 ("IPOs of companies listing on the Indian exchanges can be applied for online with a BHIM UPI app.", "with an IPO (Initial Public Offering) with your BHIM UPI app.", u)])

u = "https://zerodha.com/varsity/chapter/nifty-futures"
add("s105", "impact cost meaning", [
 ("Impact cost is the cost that a buyer or a seller needs to bear when executing a transaction in a given security.", "Impact Cost is defined as the cost that a buyer or a seller needs to bear when executing a transaction in a given security.", u),
 ("Impact cost is a measure to gauge market liquidity.", "It is a measure to gauge the market liquidity", u),
 ("Impact cost is measured separately for the buy-side and the sell-side and varies according to the size of the transaction.", "It is measured separately for the buy-side & the sell-side and varies according to the size of the transaction.", u)],
 query_type="definition_concept")

u = S + "trading-and-markets/margins/margin-trading-facility/articles/selling-holdings-with-open-buy-mtf-position"
add("s106", "how do I keep my MTF position from getting cancelled?", [
 ("Selling shares from regular holdings on the same day as an MTF buy should be avoided to keep the MTF position unaffected.", "Avoid selling shares from regular holdings on the same day as an MTF buy", u),
 ("At the end of the trading day, the system nets off the MTF buy and the CNC sell in the same stock.", "At the end of the trading day, the system nets off these two transactions.", u)])

u = "https://zerodha.com/z-connect/tradezerodha/kite/two-factor-authentication-2fa"
add("s107", "what do I need for the first login to the kite mobile app?", [
 ("The first login to Kite mobile requires a username and password and an SMS OTP.", "The first login to Kite mobile requires a username and password (1FA) and an SMS OTP (2FA)", u),
 ("After the first login, the biometric device lock kicks in for subsequent 2FA.", "after which, the biometric device lock kicks in for subsequent 2FA.", u),
 ("The Kite mobile app has a mandatory biometric device lock.", "The Kite mobile app has a mandatory biometric device lock", u)])

u = "https://zerodha.com/marketintel/bulletin/465704/revision-in-bse-transaction-charges-from-january-1-2027"
add("s108", "Which securities do the revised BSE equity cash transaction charges apply to?", [
 ("The revised BSE equity cash charges apply to securities in groups A, B, E, F, FC, G, GC, NS, NT, W and T.", "The revised equity cash charges apply to securities in groups A, B, E, F, FC, G, GC, NS, NT, W and T.", u),
 ("The revised BSE transaction charges are effective January 1, 2027.", "effective January 1, 2027.", u)],
 time_sensitive=True, query_type="factual_lookup")

u = S + "account-opening/charges-at-zerodha/articles/what-is-the-annual-maintenance-charge"
add("s109", "secondary demat account AMC", [
 ("A secondary demat account is charged ₹300 + 18% GST annually for each account separately.", "you will be charged ₹300 + 18% GST annually (₹75 + 18% GST quarterly) for each account separately", u),
 ("Accounts do not qualify as BSDA accounts when there are multiple demat accounts.", "Your accounts will not qualify as BSDA accounts when you have multiple demat accounts.", u),
 ("Referral points can be used to pay AMC, and the waiver for one year of AMC requires 900 reward points.", "The waiver for one year of AMC requires 900 reward points.", u)],
 time_sensitive=True, query_type="numeric_policy")

u = "https://zerodha.com/varsity/chapter/clearing-and-settlement-process"
add("s110", "so what happens to my shares after I sell them, with this earmarking thing?", [
 ("Under earmarking, shares are no longer debited from the client's account and are only earmarked for settlement.", "shares are no longer debited from the client’s account; they are only earmarked for settlement.", u),
 ("On settlement day, the shares are debited from the investor's account and credited to the clearing corporation.", "On settlement day, the shares are debited from the investor’s account and credited to the clearing corporation.", u),
 ("The earmarking process has been made mandatory from November 2022.", "The new earmarking process has been made mandatory from November 2022.", u)],
 time_sensitive=True, query_type="definition_concept")

u = "https://zerodha.com/varsity/chapter/commonly-used-jargons"
add("s111", "How do I short a stock?", [
 ("To short a stock, the stock to be shorted is selected and sell is clicked.", "you select the stock you wish to short and click on sell.", u),
 ("When shorting, the stock is first sold at a price perceived as high and bought back at a lower price later.", "you first sell at a price you perceive as high to buy it back at a lower price later.", u),
 ("Shorting reflects a bearish view, and the trade profits if the stock price goes down.", "When you short, you have a bearish view of the stock. You profit if the stock price goes down.", u)])

u = S + "trading-and-markets/corporate-actions/general/articles/irp-stage-insolvency-resolution-process-ibc"
add("s112", "IRP meaning", [
 ("IRP, or Corporate Insolvency Resolution Process, is a procedure established under the Insolvency and Bankruptcy Code, 2016.", "IRP, or Corporate Insolvency Resolution Process, is a procedure established under the Insolvency and Bankruptcy Code, 2016.", u),
 ("Financial creditors can initiate the insolvency resolution process when a corporate debtor defaults on repayment of creditors' dues.", "Financial creditors can initiate the insolvency resolution process when a corporate debtor defaults on repayment of creditors' dues.", u),
 ("Once the NCLT admits the application, the company's assets freeze for six months.", "Once the NCLT admits the application, the company's assets freeze for six months.", u)],
 time_sensitive=True, query_type="definition_concept")

u = "https://zerodha.com/open-account/minor"
add("s113", "Which documents are required to open a minor account online?", [
 ("Opening a minor account online requires the child's PAN and Aadhaar.", "Child’s PAN & Aadhaar", u),
 ("Opening a minor account online requires the guardian's PAN and the guardian's address proof.", "Guardian’s PAN", u),
 ("Proof of date of birth can be a birth certificate, school leaving certificate, passport or mark sheet issued by a higher secondary board.", "Birth certificate, school leaving certificate, passport or mark sheet issued by a higher secondary board as proof of date of birth", u),
 ("Zerodha accounts can be opened for multiple children.", "Yes, you can open accounts for multiple children.", u)])

u = "https://zerodha.com/varsity/chapter/who-can-raise-funds-on-sse"
add("s114", "Which organisations can list on the social stock exchange?", [
 ("As per Sebi, non-profit organizations (NPOs) and for-profit social enterprises (FPEs) can list on the social stock exchange.", "two types of entities – non-profit organizations (NPOs) and for-profit social enterprises (FPEs) – can list on the social stock exchange.", u),
 ("India offers NPOs and FPEs a shared platform on the social stock exchange.", "India offers both these entities a shared platform.", u)],
 query_type="factual_lookup")

u = "https://account.zerodha.com/account"
add("s115", "how do I reactivate my dormant Zerodha account, and how long does it take?", [
 ("The reactivation process is started by visiting signup.zerodha.com/rekyc.", "Visit signup.zerodha.com/rekyc to start the reactivation process.", u),
 ("The account is reactivated within 24 - 48 hours of completing the steps.", "The account will be reactivated within 24 - 48 hours of completing the steps.", u),
 ("Dormant account holders continue to receive cash and stock dividends.", "dormant account holders will continue to receive cash and stock dividends.", u)],
 time_sensitive=True)

u = S + "trading-and-markets/alerts-and-nudges/kite-error-messages/articles/market-order-rejected-fno"
add("s116", "market order rejected try limit order", [
 ("The error is displayed when market orders are placed for equity stocks or F&O contracts that have no volume.", "This error message is displayed when you place market orders for equity stocks or F&O contracts that have no volume", u),
 ("To trade in instruments with no volume, a limit order should be placed.", "To trade in such instruments, place a  limit order.", u)])

u = S + "your-zerodha-account/account-modification-and-segment-addition/account-modification/articles/how-do-i-deactivate-f-o-on-my-account"
add("s117", "I deactivated F&O on my account, how do I get it back?", [
 ("Once the F&O segment is deactivated, the F&O activation process must be completed to activate it again.", "you’ll need to complete the  F&O activation process to activate it again", u),
 ("The F&O segment is deactivated within 2 working days.", "Your F&O segment will be deactivated within 2 working days.", u)],
 time_sensitive=True)

u = S + "account-opening/glossary/stock-markets/articles/what-is-a-demat-account"
add("s118", "my mobile isn't linked to aadhaar, can I still open a demat account?", [
 ("If the mobile number is not linked to Aadhaar, the offline account opening process can be followed.", "If your mobile number is not linked to your Aadhaar, you can follow the  offline account opening process.", u),
 ("Opening a demat account online requires a mobile number linked to Aadhaar for verification.", "You'll need your mobile number linked to your Aadhaar for verification.", u)])

u = S + "console/profile/killswitch/articles/what-is-the-kill-switch"
add("s119", "I paused trading with kill switch, how do I turn my segment back on?", [
 ("To enable a segment, the user visits console.zerodha.com/account/segment-activation.", "Visit  console.zerodha.com/account/segment-activation.", u),
 ("The toggle switch for the particular segment is clicked, followed by Continue.", "Click on the toggle switch for the particular segment and then _Continue._", u),
 ("E-mail or Mobile is selected to receive the OTP, and Continue is clicked.", "Select _E-mail or Mobile_ to receive the OTP to your registered e-mail ID or mobile number and click on _Continue._", u),
 ("The OTP received is entered and Verify is clicked.", "Enter the OTP you received and click on _Verify._", u)],
 query_type="howto_procedure")

u = S + "trading-and-markets/trading-faqs/general/articles/mis-not-allowed-on-certain-scrips"
add("s120", "why won't kite let me place an intraday order on this stock?", [
 ("Intraday orders cannot be placed for stocks with low liquidity or trading volume.", "You cannot place intraday orders for stocks with low liquidity or trading volume", u),
 ("Zerodha blocks intraday orders for stocks with high margin requirements.", "Zerodha blocks intraday orders for stocks with high margin requirements", u),
 ("Intraday orders cannot be placed for stocks in special categories including Trade-to-Trade (T2T), Graded Surveillance Measures (GSM), and the Unsolicited SMS category.", "and the Unsolicited SMS category.", u)])

u = S + "trading-and-markets/kite-features/nudges/articles/what-is-nudge"
add("s121", "why did kite warn me that the stock price dropped because of a bonus or split?", [
 ("A nudge is displayed for stocks undergoing corporate action such as bonus or stock split.", "This nudge is displayed to inform the users that the sudden drop in the stock price is due to a corporate action and not because of a loss.", u),
 ("A nudge is displayed for companies undergoing the Insolvency Resolution Process (IRP).", "This nudge is displayed for companies that are undergoing IRP", u),
 ("Stocks with market cap under ₹100 crores tend to be illiquid.", "Stocks with market cap under ₹100 crores tend to be illiquid.", u)],
 time_sensitive=True)

u = S + "trading-and-markets/alerts-and-nudges/kite-error-messages/articles/p-zp-category-stocks"
add("s122", "why can't I buy this stock, it says purchases are blocked?", [
 ("The rejection message is displayed when buying P or ZP category stocks.", "This rejection message is displayed when you buy P or ZP category stocks.", u),
 ("P or ZP category stocks are not listed on CDSL and cannot be delivered to the demat account.", "These stocks are not listed on CDSL and cannot be delivered to your demat account.", u)])

u = S + "your-zerodha-account/your-profile/ticket-creation/articles/how-do-i-create-a-ticket-at-zerodha"
add("s123", "How many files can I attach to a support ticket, and how long does Zerodha take to reply?", [
 ("A support ticket can have a maximum of 6 attached files, each smaller than 5 MB.", "maximum 6 files, each smaller than 5 MB", u),
 ("Zerodha replies to a ticket within 2 working days.", "Zerodha will reply to your ticket within 2 working days.", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "trading-and-markets/alerts-and-nudges/nudges/articles/disable-order-slicing-nudge"
add("s124", "why does kite say my large order will be split into smaller orders?", [
 ("The order slicing nudge informs that a large order will be split into multiple smaller orders to comply with exchange freeze quantity limits.", "your large order will be split into multiple smaller orders to comply with exchange freeze quantity limits.", u),
 ("Disabling the nudge does not affect the order slicing functionality.", "Disabling the nudge will not affect the order slicing functionality.", u)])

u = "https://zerodha.com/open-account/nri"
add("s125", "I'm an NRI living in a grey-listed country, can I still open the account online?", [
 ("NRIs living in an FATF grey-listed country can apply online but must print, sign and courier the forms to Zerodha.", "If you live in an FATF grey-listed country, you can apply online but must print, sign and courier the forms to us.", u),
 ("An NRI demat account can be opened online by applying, completing video verification and eSign.", "You can apply, complete video verification and eSign fully online.", u)])

u = S + "account-opening/nri-account-opening/process-nri/articles/documents-required-for-nri"
add("s126", "my residential status on the income tax site still shows resident, is that a problem for opening an NRI account?", [
 ("NRIs and PIOs must ensure that their residential status is marked as Non-resident on the Income Tax Department (ITD) website before opening an account.", "must ensure that their residential status is marked as Non-resident on the Income Tax Department (ITD) website before opening an account.", u),
 ("Soft copies of all required supporting documents can be uploaded while submitting the application for an NRI demat account online.", "You can upload soft copies of all required supporting documents while submitting your application", u)])

import json
with open('/workspace/zerodha_rag/golden/work/gen_batch6.json', 'w', encoding='utf-8') as f:
    json.dump(C, f, ensure_ascii=False, indent=1)
print(len(C))

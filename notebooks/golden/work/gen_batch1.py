# -*- coding: utf-8 -*-
# Phase 3 generation, batch 1 (s000-s031). Written in-session by the agent.
S = "https://support.zerodha.com/category/"
C = []
def add(sid, query, statements, time_sensitive=False, query_type=None, style=None, note=None):
    C.append(dict(source_id=sid, query=query, statements=[dict(text=t, quote=q, url=u) for (t, q, u) in statements],
                  time_sensitive=time_sensitive, query_type_override=query_type, style_override=style, gen_note=note))

u = S + "trading-and-markets/trading-faqs/trading-categories-and-groups/articles/what-does-suspension-of-trading-in-a-stock-mean"
add("s000", "so what happens to my shares if trading in a stock gets suspended?", [
 ("A suspended stock cannot be traded and disappears from the Kite holdings.", "you cannot trade it and it disappears from your Kite holdings", u),
 ("Suspended stocks can still be viewed in Console if the investor owns them.", "you can still view suspended stocks in Console if you own them", u),
 ("If the company complies with regulations, the exchange may revoke the suspension and trading resumes.", "The exchange may revoke the suspension, and trading resumes.", u),
 ("If the company closes permanently, the shares have to be written off as a loss.", "You will need to write off your shares as a loss.", u)])

u = S + "account-opening/glossary/stock-markets/articles/what-is-a-demat-account"
add("s001", "demat account meaning", [
 ("A demat account, short for dematerialised account, is a digital storage space for investments.", "A demat account, short for \"dematerialised account,\" is a digital storage space for your investments.", u),
 ("A demat account stores shares and investments electronically instead of as physical share certificates.", "Instead of getting physical share certificates that you need to keep safe, everything is stored electronically.", u)],
 note="assigned passage p0078 was about opening; used the definition passage on the same page")

u = S + "account-opening/offline-account-opening/bsda/articles/how-to-open-a-basic-service-demat-account-at-zerodha"
add("s002", "How is the maintenance charge decided for a basic services demat account?", [
 ("The AMC for a BSDA is charged based on the value of the holdings.", "for BSDA is charged based on the value of your holdings.", u),
 ("For resident individuals with a BSDA value up to ₹4,00,000, the AMC is ₹0.", "Up to ₹4,00,000   |  ₹0", u),
 ("For resident individuals with a BSDA value of ₹4,00,001 to ₹10,00,000, the AMC is ₹25 per quarter plus 18% GST.", "₹4,00,001 to ₹10,00,000   |  ₹25 per quarter + 18% GST", u)],
 time_sensitive=True, query_type="numeric_policy", note="source suits numeric_policy better than definition")

u = S + "trading-and-markets/alerts-and-nudges/kite-error-messages/articles/market-order-rejected-fno"
add("s003", "market order rejected no trades in instrument", [
 ("The error appears when a market order is placed for equity stocks or F&O contracts that have no volume.", "This error message is displayed when you place market orders for equity stocks or F&O contracts that have no volume", u),
 ("To trade in such instruments, a limit order should be placed.", "To trade in such instruments, place a  limit order.", u)],
 query_type="troubleshooting")

u = S + "your-zerodha-account/transfer-of-shares-and-conversion-of-shares/transfer-securities/articles/refund-of-transfer-charges"
add("s004", "What are Zerodha's DP details for moving shares from another broker?", [
 ("Zerodha's DP name is Zerodha Broking Ltd.", "DP Name: Zerodha Broking Ltd", u),
 ("Zerodha's DP ID is 12081600/12081601/12081602.", "DP ID: 12081600/12081601/12081602", u),
 ("The Client ID for the transfer is the 8-digit Zerodha client ID.", "Client ID: Your 8-digit Zerodha client ID", u)],
 query_type="factual_lookup")

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/pis-account-yes-bank-change"
add("s005", "How much does it cost to switch the PIS bank linked to my NRI account, and how long does it take?", [
 ("Changing the PIS account linked with Zerodha costs ₹25 + 18% GST, debited from the Zerodha account.", "₹25 + 18% GST, debited from your Zerodha account.", u),
 ("Zerodha processes the PIS account change within 3 working days of receiving the documents.", "Zerodha processes the request within 3 working days of receiving the documents", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "account-opening/nri-account-opening/process-nri/articles/nri-notarised-documents"
add("s006", "In which cases can an NRI skip getting documents notarised for account opening?", [
 ("NRIs do not need to notarise documents if the KYC status is Non-resident.", "You do not need to notarise your documents if your KYC status is Non-resident", u),
 ("NRIs do not need to notarise documents if the Aadhaar is linked to an active Indian mobile number.", "or if your Aadhaar is linked to an active Indian mobile number.", u),
 ("If the KYC is not registered as Non-resident and the NRI has no access to Aadhaar, the documents must be attested or notarised.", "If your KYC is not registered as Non-resident and you do not have access to your Aadhaar, your documents must be attested or notarised", u)],
 query_type="factual_lookup")

u = S + "console/ledger/articles/interest-charges"
add("s007", "What are delayed payment charges on my funds statement?", [
 ("Delayed payment charges appear when the Zerodha account shows a negative balance.", "You will see delayed payment charges when your account shows a negative balance", u),
 ("Zerodha charges interest at 0.05% per day or 18% per annum on the debit balance.", "Zerodha charges interest at 0.05% per day (₹50 per lakh) or 18% per annum on your debit balance", u),
 ("GST does not apply to the interest charged on a debit balance.", "GST does not apply to this interest charge", u)],
 time_sensitive=True)

u = S + "account-opening/company-partnership-and-huf-account-opening/partnership/articles/documents-required-to-open-an-association-of-persons-aop-account"
add("s008", "Which financial statements does an AOP need to submit when its KYC is already registered?", [
 ("An AOP with registered KYC must submit the balance sheet of the latest two financial years with the seal and signature of the authorised signatory or members.", "A copy of the balance sheet of the latest two financial years with the seal and signature of the authorised signatory or members.", u),
 ("The AOP balance sheet must be attested by a Chartered Accountant.", "The balance sheet must also be attested by a Chartered Accountant (CA)", u),
 ("A newly incorporated AOP must submit a net-worth certificate from the chartered accountant with the UDIN number specified.", "If the AOP is newly incorporated, then a net-worth certificate from the chartered accountant with UDIN number specified", u)])

u = S + "account-opening/company-partnership-and-huf-account-opening/llp/articles/documents-for-llp"
add("s009", "LLP partner is a company extra documents", [
 ("The additional documents required when one LLP partner is a company depend on the KYC status of the company.", "The additional documents required if one partner in the LLP is a company depend on the KYC status of the company.", u),
 ("If the partner company's KYC is not registered, a board resolution on the company letterhead is required.", "Board resolution on the company letterhead", u),
 ("If the partner company's KYC is not registered, the company's certificate of incorporation with seal and signature is required.", "A copy of the certificate of incorporation with seal and signature of authorised signatory or director.", u)],
 query_type="factual_lookup")

u = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/what-is-the-procedure-to-change-the-address-for-a-huf-account"
add("s010", "Which papers do I need to send to update the address on an HUF account?", [
 ("An HUF address change requires an account modification form with the HUF seal and signature only on Column F.", "Account modification form  with the HUF seal and signature only on Column _F_", u),
 ("An HUF address change requires a non-individual KYC form with the seal and signature of the HUF and the photos of the Karta and co-parceners.", "with the seal and signature of the HUF and the photos of the Karta and co-parceners", u),
 ("An HUF address change requires the updated HUF address proof with the seal and signature.", "Updated HUF address proof with the seal and signature", u),
 ("An HUF address change requires the HUF PAN card copy with seal and signature.", "HUF PAN card copy with seal and signature", u)],
 query_type="howto_procedure")

u = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/add-a-co-parcener"
add("s011", "hey, how long does it take to add a new co-parcener to our HUF account?", [
 ("A co-parcener is added to an HUF account within 7 working days.", "The co-parcener will be added within 7 working days", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/what-will-be-the-leverage-given-to-a-company-account"
add("s012", "Does a corporate trading account get more leverage than an individual one?", [
 ("Zerodha does not offer higher leverage for corporate accounts.", "No, Zerodha will not offer you higher leverage for corporate accounts.", u),
 ("Zerodha does not distinguish between clients and maintains a standard leverage system.", "Zerodha does not distinguish between clients and has always maintained a standard leverage system.", u),
 ("All brokerage firms in India offer the same maximum intraday leverage.", "All brokerage firms in India offer the same maximum intraday leverage.", u)],
 query_type="factual_lookup")

u = "https://zerodha.com/"
add("s013", "zerodha intraday brokerage per trade", [
 ("Zerodha charges a flat ₹20 for intraday and F&O trades.", "flat ₹20 intraday and F&O trades", u),
 ("Zerodha offers free equity delivery and direct mutual funds.", "Free equity delivery", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "console/segments/segment-addition/articles/segments-enabled"
add("s014", "Where can I see which trading segments are active on my account?", [
 ("On the Kite app, the active segments can be checked by tapping on the Client ID and then on Profile.", "Tap on the _Client ID._", u),
 ("On Kite web, the active segments can be checked by clicking on the Client ID and then on the name.", "Click on the _Client ID._", u),
 ("Clicking on any active segment redirects to Console, where the segment can be disabled using the Kill switch.", "you will be redirected to Console, where you can disable them using the  Kill switch  feature.", u)],
 query_type="howto_procedure")

u = S + "trading-and-markets/charts-and-orders/gtt/articles/why-was-my-sell-gtt-order-rejected"
add("s015", "can you tell me why my sell GTT didn't go through?", [
 ("A sell GTT order can be rejected if the holdings were not authorised using CDSL TPIN.", "You need to pre-authorise sell GTT orders using  CDSL TPIN", u),
 ("A GTT order is rejected by the exchange if there are not enough holdings of the stock in the demat account.", "If you do not have enough holdings of the specific stock in your demat account, the exchange will reject your GTT order.", u),
 ("The exchange rejects GTT orders if the shares have undergone a series change.", "The exchange rejects GTT orders if the shares have undergone a  series change.", u),
 ("GTT orders are rejected if the segment was disabled using the Kill switch.", "If you have disabled the segment using the  Kill Switch  feature, the exchange will reject GTT orders triggered for that segment.", u)],
 query_type="troubleshooting")

u = S + "trading-and-markets/margins/margin-trading-facility/articles/selling-holdings-with-open-buy-mtf-position"
add("s016", "Why does selling shares I already own affect an MTF buy position taken the same day?", [
 ("At the end of the trading day, the system nets off an MTF buy position and a CNC sell order in the same stock.", "At the end of the trading day, the system nets off these two transactions.", u),
 ("The MTF buy position gets offset by the CNC sell order, so no MTF position is created.", "Your MTF buy position for 100 shares gets offset by the CNC sell order, and no MTF position is created", u),
 ("Selling shares from regular holdings on the same day as an MTF buy should be avoided to keep the MTF position unaffected.", "Avoid selling shares from regular holdings on the same day as an MTF buy", u)])

u = S + "your-zerodha-account/your-profile/general-profile-questions/articles/i-am-getting-a-lot-of-unsolicited-stocks-tips-sms-messages-ever-since-i-opened-a-trading-account-how"
add("s017", "stop spam stock tip messages", [
 ("Zerodha has started an initiative at fightstocktips.zerodha.com to help stop unsolicited stock tip messages.", "Zerodha has started an initiative at  fightstocktips.zerodha.com  to help stop this nuisance.", u),
 ("Zerodha warns users if a penny stock is potentially being used for a pump-and-dump scheme.", "Zerodha also warns you if a penny stock is potentially being used for a pump-and-dump scheme", u),
 ("The TRAI DND 3.0 mobile app allows reporting unsolicited calls and SMS.", "The app allows you to report unsolicited calls and SMS", u)],
 query_type="howto_procedure")

u = S + "console/profile/killswitch/articles/what-is-the-kill-switch"
add("s018", "if I pause a segment with kill switch, will my GTT orders still go through?", [
 ("If a segment is disabled, GTT orders triggered in that segment are rejected.", "if you have disabled the segment, your orders will be rejected.", u),
 ("Basket orders and SIPs that get triggered are also rejected if the segment is disabled.", "The same applies to basket orders and SIPs that get triggered.", u),
 ("The demat account remains open with Zerodha even if a segment is disabled, so AMC is still charged.", "remains open with Zerodha. Hence, you will still be charged", u)],
 time_sensitive=True, query_type="factual_lookup")

u = S + "trading-and-markets/alerts-and-nudges/kite-error-messages/articles/kite-order-rejections"
add("s019", "Why can't I find my rejected order in the order book?", [
 ("Zerodha rejects some orders through an additional layer of order validation before they are sent to the exchanges.", "Zerodha rejects them before they are sent to the exchanges.", u),
 ("Orders rejected by Zerodha's validation cannot be found in the order book.", "You cannot find such orders in the order book", u),
 ("The rejection reason for such orders can be seen in the order status notification.", "you can see the rejection reason in the order status notification.", u)])

u = S + "trading-and-markets/trading-faqs/general/articles/mis-not-allowed-on-certain-scrips"
add("s020", "Why are intraday orders blocked on certain stocks?", [
 ("Zerodha blocks intraday orders during high volatility periods to prevent losses beyond the available account funds.", "Zerodha blocks intraday orders during high volatility periods to prevent losses beyond your available account funds", u),
 ("Intraday orders cannot be placed for stocks with low liquidity or trading volume.", "You cannot place intraday orders for stocks with low liquidity or trading volume", u),
 ("Zerodha blocks intraday orders for stocks with narrow circuit limits.", "Zerodha blocks intraday orders for stocks with narrow  circuit limits", u),
 ("Intraday orders cannot be placed for stocks in special categories including Trade-to-Trade (T2T) and Graded Surveillance Measures (GSM).", "You cannot place intraday orders for stocks in special categories including  Trade-to-Trade (T2T)", u)])

u = S + "trading-and-markets/alerts-and-nudges/kite-error-messages/articles/p-zp-category-stocks"
add("s021", "purchases blocked CDSL doesn't allow credit", [
 ("The rejection message is displayed when buying P or ZP category stocks.", "This rejection message is displayed when you buy P or ZP category stocks.", u),
 ("P or ZP category stocks are not listed on CDSL and cannot be delivered to the demat account.", "These stocks are not listed on CDSL and cannot be delivered to your demat account.", u),
 ("If CDSL does not list a security, Zerodha cannot credit the shares in the demat account, and buy orders are blocked.", "If CDSL does not list a security, Zerodha cannot credit the shares in your demat account, and buy orders are blocked.", u)],
 query_type="troubleshooting")

u = S + "trading-and-markets/alerts-and-nudges/nudges/articles/disable-order-slicing-nudge"
add("s022", "so can I turn off that popup that says my big order will be split?", [
 ("The order slicing nudge can be disabled by request through creating a ticket.", "You can request to disable this nudge by  creating a ticket.", u),
 ("A request to disable the order slicing nudge is processed within 3 working days.", "Your request will be processed within 3 working days.", u),
 ("Disabling the nudge does not affect the order slicing functionality.", "Disabling the nudge will not affect the order slicing functionality.", u)],
 time_sensitive=True, query_type="howto_procedure")

u = S + "your-zerodha-account/account-modification-and-segment-addition/account-modification/articles/how-do-i-deactivate-f-o-on-my-account"
add("s023", "how do I switch off futures and options on my account?", [
 ("The F&O segment can be deactivated by filling the account modification form.", "You can deactivate your F&O segment by submitting an account modification form", u),
 ("For individual accounts, the account modification form is e-signed and submitted by creating a ticket.", "Submit the form by  creating a ticket.", u),
 ("The F&O segment is deactivated within 2 working days.", "Your F&O segment will be deactivated within 2 working days.", u)],
 time_sensitive=True, query_type="howto_procedure")

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/migrate-from-orbis-to-zerodha-s-non-pis"
add("s024", "What can I trade after moving from Orbis to a Zerodha Non-PIS account?", [
 ("A Non-PIS account allows trading equity delivery, intraday, and BTST.", "Trade equity delivery, intraday, and BTST", u),
 ("A Non-PIS account allows trading Futures & Options (F&O) directly.", "Trade Futures & Options (F&O)  directly", u),
 ("A Non-PIS account allows pledging securities for margin and investing in mutual funds.", "Pledge securities  for margin", u),
 ("NRO Non-PIS accounts pay reduced brokerage of 0.5% or ₹50 per executed order, whichever is lower.", "NRO Non-PIS accounts will pay reduced brokerage of 0.5% or ₹50 per executed order (whichever is lower)", u)],
 time_sensitive=True)

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/pis-account-mapping-to-zerodha-account"
add("s025", "Can an NRI use one PIS account with two different brokers?", [
 ("Only one broker can be mapped to each PIS account.", "only one broker can be mapped to each PIS account.", u),
 ("NRIs who want to trade with multiple brokers can use a PIS extension account with select banks that offer this facility.", "you can use a PIS extension account with select banks that offer this facility.", u),
 ("HDFC Bank, Axis Bank, IndusInd Bank and ICICI Bank offer PIS extension accounts.", "Banks that offer PIS extension accounts:", u)])

u = S + "trading-and-markets/trading-faqs/general/articles/generate-cdsl-tpin"
add("s026", "I forgot my CDSL TPIN, how can I get it again from the Kite app?", [
 ("On the Kite app, the TPIN can be regenerated by tapping on Portfolio, then the authorise icon, then Forgot CDSL TPIN.", "Tap on _Forgot CDSL TPIN?_", u),
 ("The TPIN is sent to the registered email and phone number.", "TPIN will be sent to the registered email and phone number.", u),
 ("For NRI accounts, CDSL sends the TPIN only to the registered email address.", "For NRI accounts, CDSL sends the TPIN only to your registered email address.", u)],
 query_type="howto_procedure")

u = S + "account-opening/nri-account-opening/process-nri/articles/address-change-nri-account"
add("s027", "NRI address change charges and time", [
 ("An NRI address change costs ₹25 + 18% GST, debited from the Zerodha account.", "₹25 + 18% GST, debited from your Zerodha account.", u),
 ("Zerodha processes an NRI address change within 3 working days of receiving the documents.", "Zerodha processes the request within 3 working days of receiving the documents", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "trading-and-markets/kite-features/nudges/articles/what-is-nudge"
add("s028", "so what are those warning alerts that pop up on kite before I place an order?", [
 ("Nudges are real-time alerts shown on Kite that warn users of risks associated with a trade before execution.", "Nudges are real-time alerts shown on Kite, our trading platform, that warn users of risks associated with a particular trade", u),
 ("Nudge alerts show up on the order window.", "Nudge alerts show up on the order window.", u),
 ("A nudge is displayed when trading in Trade to Trade (T2T) stocks.", "This nudge is displayed when trading in T2T stocks.", u),
 ("A nudge is displayed for stocks undergoing corporate action such as bonus or stock split.", "This nudge is displayed to inform the users that the sudden drop in the stock price is due to a corporate action", u)],
 query_type="definition_concept")

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/difference-between-pis-and-non-pis"
add("s029", "How does brokerage differ between PIS and Non-PIS accounts for NRIs?", [
 ("For a PIS account, brokerage is 0.5% or ₹200 per executed order, whichever is lower.", "Brokerage is 0.5% or ₹200 per executed order, whichever is lower.", u),
 ("For a Non-PIS account, brokerage is 0.5% or ₹50 per executed order, whichever is lower.", "Brokerage is 0.5% or ₹50 per executed order, whichever is lower.", u),
 ("Banks charge up to ₹300 per contract note for PIS accounts, while Non-PIS accounts have no charges for contract notes.", "Banks charge up to ₹300 per contract note (per day of trading).", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/nri-funds-not-seen-on-trading-account"
add("s030", "I added money to my PIS account but it's not showing in Zerodha, why?", [
 ("PIS funds update one day after they are added to the PIS account, only during market hours.", "Funds update one day after you add them to your PIS account, only during market hours.", u),
 ("PIS funds may not appear if the PIS account is not mapped to Zerodha.", "Your PIS account may not be mapped to Zerodha.", u),
 ("Funds transferred on bank holidays are updated one working day after the next bank working day.", "Funds transferred on bank holidays will be updated one working day after the next bank working day.", u)],
 time_sensitive=True, query_type="troubleshooting")

u = S + "your-zerodha-account/your-profile/ticket-creation/articles/how-do-i-create-a-ticket-at-zerodha"
add("s031", "can you tell me how to raise a complaint with Zerodha support?", [
 ("Queries or complaints can be submitted by creating a ticket on Zerodha's support portal.", "You can submit queries or raise complaints by creating a ticket on Zerodha's support portal.", u),
 ("To create a ticket, the user scrolls to the bottom of the relevant support article and taps on Create ticket.", "Scroll to the bottom of the page and tap on _Create ticket._", u),
 ("Zerodha replies to a ticket within 2 working days.", "Zerodha will reply to your ticket within 2 working days.", u)],
 time_sensitive=True, query_type="howto_procedure")

import json
with open('/workspace/zerodha_rag/golden/work/gen_batch1.json', 'w', encoding='utf-8') as f:
    json.dump(C, f, ensure_ascii=False, indent=1)
print(len(C))

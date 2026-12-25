# -*- coding: utf-8 -*-
# Phase 3 generation, batch 2 (s032-s052).
S = "https://support.zerodha.com/category/"
C = []
def add(sid, query, statements, time_sensitive=False, query_type=None, style=None, note=None):
    C.append(dict(source_id=sid, query=query, statements=[dict(text=t, quote=q, url=u) for (t, q, u) in statements],
                  time_sensitive=time_sensitive, query_type_override=query_type, style_override=style, gen_note=note))

u = S + "trading-and-markets/corporate-actions/general/articles/what-are-trade-to-trade-stocks"
add("s032", "can I sell a T2T stock on the same day I bought it?", [
 ("Intraday trading is not allowed in Trade to Trade (T2T) stocks.", "You cannot trade these stocks intraday, as all buy and sell transactions require compulsory delivery.", u),
 ("A T2T stock bought today can only be sold on the next trading day (T+1 day).", "You can only sell your T2T stocks on the next trading day (T+1 day).", u)])

u = "https://smallcase.zerodha.com/"
add("s033", "What is a smallcase?", [
 ("A smallcase is a basket of stocks that reflects an idea.", "A smallcase is a basket of stocks that reflects an idea", u)],
 query_type="definition_concept", note="assigned passage was testimonials; used the definition on the same page")

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/convert-nro-pis-account-to-nro-non-pis-account"
add("s034", "Which documents are needed to move from an NRO PIS account to an NRO Non-PIS account?", [
 ("Converting an NRO PIS account to an NRO Non-PIS account requires creating a ticket with Zerodha.", "You need to  create a ticket  with Zerodha and submit the following documents", u),
 ("The conversion requires an account modification form.", "Download and fill the account modification form", u),
 ("The conversion requires a tariff sheet signed in the Client Signature box.", "Sign in the _Client Signature box_", u),
 ("Zerodha updates the new account details within 3 working days.", "Zerodha will update your new account details within 3 working days.", u)],
 time_sensitive=True)

u = S + "account-opening/charges-at-zerodha/articles/what-is-the-annual-maintenance-charge"
add("s035", "What is the yearly demat maintenance charge for an individual account and for an NRI account?", [
 ("For individual, HUF, and partnership firm accounts, the annual AMC is ₹300 + 18% GST.", "Individual, HUF, and partnership firms   |  ₹300 + 18% GST", u),
 ("For NRI accounts, the annual AMC is ₹500 + 18% GST.", "NRI   |  ₹500 + 18% GST", u),
 ("There is no AMC for minor accounts at Zerodha.", "There is no AMC for  minor accounts at Zerodha.", u)],
 time_sensitive=True, query_type="numeric_policy")

u = "https://zerodha.com/products"
add("s036", "what's the difference between coin and console?", [
 ("Console is the central dashboard for a Zerodha account.", "The central dashboard for your Zerodha account.", u),
 ("Coin lets users buy direct mutual funds online, commission-free.", "Buy direct mutual funds online, commission-free, delivered directly to your Demat account.", u)])

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/what-is-a-pis-letter-and-how-do-i-get-this-pis-letter"
add("s037", "how much of a single Indian company can one NRI own under PIS?", [
 ("An individual NRI cannot invest more than 5% in any single Indian company.", "You cannot invest more than 5% in any single Indian company.", u),
 ("All NRIs combined cannot exceed certain investment percentages (10%, 24%, 30%, 40%, or 49%) in any company.", "All NRIs combined cannot exceed certain investment percentages (10%, 24%, 30%, 40%, or 49%) in any company", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "trading-and-markets/corporate-actions/general/articles/irp-stage-insolvency-resolution-process-ibc"
add("s038", "can I buy shares of a company that is going through insolvency proceedings?", [
 ("As per Zerodha's policy, fresh buying is blocked in stocks under IRP stage 1 and above.", "fresh buying is blocked in stocks under IRP stage 1 and above", u),
 ("IRP, or Corporate Insolvency Resolution Process, is a procedure established under the Insolvency and Bankruptcy Code, 2016.", "IRP, or Corporate Insolvency Resolution Process, is a procedure established under the Insolvency and Bankruptcy Code, 2016.", u)])

u = "https://zerodha.com/investments"
add("s039", "can I buy direct mutual funds through Zerodha, and how much commission do I save?", [
 ("Zerodha lets investors invest in over 2000 direct mutual funds directly without a distributor.", "Invest in over 2000 direct mutual funds directly without a distributor.", u),
 ("Investing in direct mutual funds saves up to 1.5% in commissions every year.", "Save up to 1.5% in commissions every year.", u)])

u = "https://zerodha.com/products/api"
add("s040", "how much does the kite connect API cost per month?", [
 ("The Kite Connect Personal plan is free.", "Personal (Free)", u),
 ("The Kite Connect plan with realtime WebSocket streaming and historical candle data costs ₹500 per month.", "historical candle data for ₹ 500 / month", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "account-opening/nri-account-opening/process-nri/articles/what-is-the-procedure-for-a-foreign-national-to-open-an-account-at-zerodha"
add("s041", "what's the account opening fee for a foreign national, and how long does processing take?", [
 ("The account opening charge for a foreign national is ₹500 for equity trading and demat accounts.", "The account opening charge is ₹500 for equity trading and demat accounts.", u),
 ("The processing time for a foreign national account is up to 72 working hours.", "Up to 72 working hours", u),
 ("Foreign nationals living in blacklisted countries cannot open an account with Zerodha.", "Foreign nationals living in blacklisted countries, as per the list, cannot open an account with Zerodha.", u)],
 time_sensitive=True, query_type="numeric_policy")

u = "https://zerodha.com/products/kite"
add("s042", "can I apply for an IPO through kite using UPI?", [
 ("IPOs can be applied for online using a BHIM UPI app.", "invest in companies listing on the Indian exchanges with an IPO (Initial Public Offering) with your BHIM UPI app.", u)])

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/hdfc-enet-form-cbx"
add("s043", "why do I need to submit the HDFC E-Net form, and how long does HDFC take to approve it?", [
 ("The HDFC E-Net form (CBX) is submitted to view the PIS account balance and update the available funds in Kite.", "You need to submit the HDFC E-Net form (CBX) to view your  PIS account  balance and update the available funds in Kite.", u),
 ("HDFC Bank approves the CBX form within 3-5 working days after receiving it.", "HDFC Bank will approve your CBX form within 3-5 working days after receiving it.", u),
 ("HDFC Bank rejects the form if the name and signature do not match HDFC Bank's records.", "HDFC Bank will reject your form if these details don't match.", u)],
 time_sensitive=True)

u = S + "account-opening/nri-account-opening/process-nri/articles/nri-proof-attestation-rupeeflo"
add("s044", "rupeeflo document attestation countries", [
 ("Zerodha has partnered with Rupeeflo to assist NRIs with attesting or notarising documents.", "Zerodha has partnered with to assist NRIs with attesting or notarising documents.", u),
 ("The Rupeeflo service is available to NRIs in the USA, United Kingdom, Singapore, UAE, Saudi Arabia and all European countries.", "All European countries", u)])

u = S + "account-opening/nri-account-opening/process-nri/articles/convert-resident-account-to-nri-account"
add("s045", "I'm moving abroad, can I change my resident account to an NRI one, and how long does that take?", [
 ("A resident demat account can be converted to an NRI demat account by couriering the required forms and documents and a ₹500 account opening fee to Zerodha.", "and a ₹500 account opening fee (by cheque) to Zerodha.", u),
 ("A resident account can only be converted to a Non-Resident Ordinary (NRO) account, not a Non-Resident External (NRE) account.", "You can only convert to a Non-Resident Ordinary (NRO) account, not a Non-Resident External (NRE) account.", u),
 ("The conversion takes up to 7 working days, during which Kite cannot be accessed.", "The conversion takes up to 7 working days, during which you cannot access Kite", u)],
 time_sensitive=True)

u = "https://zerodha.com/open-account"
add("s046", "Which documents do I need to open a Zerodha account online?", [
 ("Opening a Zerodha account online requires the PAN number.", "PAN number", u),
 ("Opening a Zerodha account online requires an Aadhaar card linked with a phone number for OTP verification.", "Aadhaar Card (Linked with a phone number for OTP verification)", u),
 ("Opening a Zerodha account online requires a cancelled cheque or bank account statement to link the bank account.", "Cancelled cheque or bank account statement (To link your bank account)", u),
 ("Income proof is required only to trade in Futures & Options.", "Income proof (Required only if you wish to trade in Futures & options)", u)])

u1 = "https://zerodha.com/open-account/minor"
u2 = "https://zerodha.com/products/console"
add("s047", "How is a minor's investment income taxed, and can Console give me tax-ready reports for it?", [
 ("Income earned by a minor from investments, such as capital gains and dividends, is generally clubbed with the income of the higher-earning parent.", "is generally clubbed with the income of the higher-earning parent.", u1),
 ("Console provides tax-ready reports covering capital gains and the grandfathering clause for a full financial year.", "Tax-ready reports covering everything from capital gains to “grandfathering clause” for a full financial year", u2),
 ("Console shows per-trade charge breakdowns showing brokerage and STT.", "with per-trade charge breakdowns showing brokerage, STT etc.", u2)])

u1 = S + "account-opening/nri-account-opening/process-nri/articles/immigration-document-for-nri"
u2 = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/process-to-close-a-non-individual-zerodha-account"
u3 = S + "account-opening/nri-account-opening/process-nri/articles/documents-required-for-nri"
add("s048", "For NRI accounts, when is an immigration proof needed, and which income proofs are accepted? Also, how long does closing a non-individual account take?", [
 ("If an NRI submits documents physically in India or gets them notarised while visiting India, Zerodha requires proof of current physical presence in the country.", "Zerodha requires proof of your current physical presence in the country.", u1),
 ("Physical presence in India can be verified with a copy of the passport page displaying the latest immigration arrival stamp.", "submitting a copy of your passport page displaying your latest immigration arrival stamp.", u1),
 ("NRIs must submit income proof when opening an account because NRIs are classified as Clients of Special Category (CSC).", "Because NRIs are classified as Clients of Special Category (CSC), you must submit income proof when opening an account.", u3),
 ("Once Zerodha receives the documents, closure of a non-individual account is completed within 48 working hours.", "the closure process will be completed within 48 working hours.", u2)],
 time_sensitive=True)

u1 = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/trust-account"
u2 = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/how-to-open-a-corporate-account-for-a-private-or-public-company"
add("s049", "when the KYC is already registered, what balance sheet and annexure do a trust and a company each have to submit?", [
 ("A trust with registered KYC must submit the latest two financial years' balance sheet copy with the seal and signature of the authorised signatory or trustee.", "The latest two financial years' balance sheet copy with the seal and signature of the authorised signatory or trustee.", u1),
 ("A trust with registered KYC must submit Annexure 4 on the trust letterhead.", "Annexure 4 on the trust letterhead", u1),
 ("A company with registered KYC must submit a board resolution on the company letterhead.", "Board resolution on the company letterhead", u2),
 ("A company with registered KYC must submit a declaration for Memorandum of Association (MOA) and Articles of Association (AOA).", "Declaration for Memorandum of Association (MOA) and Articles of Association (AOA)", u2)])

u1 = S + "account-opening/nri-account-opening/pis-non-pis/articles/mismatch-between-the-pis-account-balance-and-what-is-updated-on-kite"
u2 = S + "account-opening/nri-account-opening/trading/articles/what-is-the-trading-process-and-rules-for-nri-accounts"
u3 = S + "account-opening/nri-account-opening/trading/articles/segments-in-which-nris-are-allowed-to-trade"
add("s050", "why is my kite balance lower than my PIS balance, how do I add money to a non-PIS account, and can NRIs do intraday on NRE-PIS?", [
 ("Zerodha updates funds on Kite after reducing 0.5% of the PIS closing balance.", "0.5% of your PIS closing balance", u1),
 ("Zerodha reduces bank reporting charges of ₹118 (₹100 + 18% GST) from the PIS balance.", "Bank reporting charges of ₹118 (₹100 + 18% GST)", u1),
 ("For NRO Non-PIS accounts, fund transfer using IMPS/NEFT/RTGS is free at Zerodha.", "Fund transfer using  IMPS/NEFT/RTGS  is free at Zerodha.", u2),
 ("Intraday equity trading is not allowed for NRE-PIS accounts.", "Intraday Equity Trading   |  Allowed   |  Not allowed", u3)],
 time_sensitive=True)

u1 = "https://account.zerodha.com/account"
u2 = S + "account-opening/nri-account-opening/process-nri/articles/can-nri-account-be-opened-online"
add("s051", "Why would Zerodha ask me to redo KYC, and what happens if I don't? Also, can NRIs trade intraday?", [
 ("A Re-KYC request may be sent when there is no trading activity for 24 consecutive months.", "No trading activity for 24 consecutive months.", u1),
 ("Failure to complete the Re-KYC process could lead to the deactivation of the Zerodha account.", "Failure to complete the process could lead to the deactivation of the Zerodha account.", u1),
 ("Intraday equity trading is prohibited for NRIs under RBI and exchange regulations.", "intraday equity trading is prohibited for NRIs under RBI and exchange regulations.", u2)])

u1 = "https://zerodha.com/marketintel/bulletin/465704/revision-in-bse-transaction-charges-from-january-1-2027"
u2 = "https://zerodha.com/brokerage-calculator"
add("s052", "BSE transaction charges January 2027 change, delivery brokerage", [
 ("From January 1, 2027, BSE transaction charges in the equity cash segment are reduced from ₹375 to ₹300 per crore of turnover.", "Transaction charges in the equity cash segment have been reduced from ₹375 to ₹300 per crore of turnover", u1),
 ("From January 1, 2027, BSE transaction charges for Sensex and Bankex options are increased from ₹3,250 to ₹3,550 per crore of premium turnover.", "charges for Sensex and Bankex options have been increased from ₹3,250 to ₹3,550 per crore of premium turnover.", u1),
 ("Transaction charges for index futures and stock F&O contracts remain unchanged.", "Transaction charges for index futures and stock F&O contracts remain unchanged.", u1),
 ("Zerodha charges zero brokerage on delivery equity.", "Delivery equity", u2)],
 time_sensitive=True, note="delivery brokerage quote is weak (calculator label); critic should check")

import json
with open('/workspace/zerodha_rag/golden/work/gen_batch2.json', 'w', encoding='utf-8') as f:
    json.dump(C, f, ensure_ascii=False, indent=1)
print(len(C))

# -*- coding: utf-8 -*-
# Phase 3 generation, batch 4 (s060-s073).
S = "https://support.zerodha.com/category/"
C = []
def add(sid, query, statements, time_sensitive=False, query_type=None, style=None, note=None):
    C.append(dict(source_id=sid, query=query, statements=[dict(text=t, quote=q, url=u) for (t, q, u) in statements],
                  time_sensitive=time_sensitive, query_type_override=query_type, style_override=style, gen_note=note))

u1 = "https://zerodha.com/terms-and-conditions"
u2 = "https://zerodha.com/about/philosophy"
add("s060", "Can Zerodha guarantee that my order gets cancelled if I ask for it, and does Zerodha sell my data if its products are free?", [
 ("Zerodha cannot guarantee the cancellation or modification of an order pursuant to a client's request.", "Zerodha cannot guarantee the cancellation or modification of an order pursuant to a Client’s request to that effect.", u1),
 ("An order is cancelled or modified only if the request reaches the Exchange before the order is executed.", "The order will be cancelled or modified only if the Client’s request for cancellation or modification is received by the Exchange before it is executed.", u1),
 ("Zerodha offers equity delivery and a wide range of products for free, charging only a nominal annual maintenance fee.", "We offer equity delivery and a wide range of products for free, charging only a nominal annual maintenance fee.", u2)],
 time_sensitive=True)

u1 = S + "account-opening/nri-account-opening/process-nri/articles/convert-nri-to-resident-account"
u2 = S + "account-opening/nri-account-opening/process-nri/articles/validity-of-nri-and-non-individual-account-opening-documents"
u3 = S + "account-opening/nri-account-opening/process-nri/articles/can-nris-open-a-joint-demat-account"
add("s061", "Which income proofs work for F&O when converting an NRI account to resident, how long is a net-worth certificate valid, and what is the fee for an NRI joint account?", [
 ("Income proof for F&O can be a net worth certificate above ₹10,00,000.", "Net worth certificate above ₹10,00,000", u1),
 ("Income proof for F&O can be a bank statement for the last six months with an average balance above ₹10,000.", "Bank statement for the last six months with an average balance above ₹10,000", u1),
 ("A net-worth certificate is valid for 90 days from the date of issue.", "Valid for 90 days from the date of issue", u2),
 ("An NRI joint account requires a cheque in favour of Zerodha Broking Limited for ₹500 towards equity trading account opening charges.", "a cheque in favour of Zerodha Broking Limited for ₹500 towards equity trading account opening charges", u3)],
 time_sensitive=True)

u1 = "https://zerodha.com/privacy-policy"
u2 = "https://zerodha.com/marketintel/disclosures"
add("s062", "Why does Zerodha collect sensitive personal information, and where can I see past platform outages?", [
 ("Zerodha may ask for Sensitive Personal Data or Information while opening a trading and demat account to complete KYC.", "you may be asked for certain Sensitive Personal Data or Information", u1),
 ("Zerodha collects personal information for identity verification and background checking for account opening as per KYC and AML rules.", "identity verification and background checking for account opening as per KYC & AML Rules", u1),
 ("On 5th December 2025, order placement was affected between 02:26 PM and 02:42 PM due to a global outage at Cloudflare.", "Cloudflare, the leading global network security provider, suffered a significant global outage.", u2)],
 time_sensitive=True)

u1 = "https://zerodha.com/varsity/chapter/commonly-used-jargons"
u2 = "https://zerodha.com/varsity/chapter/social-stock-exchanges-an-introduction"
add("s063", "so when I short a stock, do I have to buy it back the same day, and what exactly is a social stock exchange?", [
 ("When shorting a stock, the stock must be bought back the same day before the market closes.", "when you short a stock, you must ensure that you buy back the stock the same day before the market closes.", u1),
 ("A short position in the cash market works only on an intraday basis.", "a short position in the cash market works only on an intraday basis.", u1),
 ("A Social Stock Exchange (SSE) acts as a bridge between less-informed but willing donors and legitimate organizations doing real social work.", "An SSE will act as a bridge between the less-informed but willing donors and legitimate organizations doing real social work.", u2)])

u = S + "account-opening/nri-account-opening/process-nri/articles/what-are-nre-and-nro-accounts-and-is-it-mandatory-to-open-a-nri-account"
add("s064", "is the interest I earn in an NRO account taxed, and what about an NRE account?", [
 ("Interest earned in an NRE bank account is tax-free.", "Interest earned is tax-free.", u),
 ("Interest earned in an NRO bank account is taxed at 30.9%.", "Interest earned is taxed at 30.9% (30% tax rate + education cess and surcharge if any).", u),
 ("An NRI cannot open a regular savings bank account in India and can only open an NRE or NRO bank account.", "can only either open a  Non-Resident External Account (NRE) bank account or a Non-Resident Ordinary Account (NRO) bank account.", u)],
 time_sensitive=True)

u = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/change-director-partner-or-authorised-person"
add("s065", "Which documents are required to change a partner in a partnership account?", [
 ("Changing a partner in a partnership account requires an account modification form.", "Account modification form", u),
 ("Changing a partner requires the latest partnership deed with the partner's or authorised signatory's signature and the firm seal.", "Latest partnership deed with the partner’s or the authorised signatory’s signature and the firm seal.", u),
 ("Changing a partner requires an authority letter on the firm letterhead.", "Authority letter on the firm letterhead with the partner’s or authorised signatory's signature and the firm seal.", u),
 ("Changing a partner requires an account closure form with the existing partner's or authorised signatory's signature and the firm seal.", "Account closure form with the existing partner’s or authorised signatory's signature and the firm seal.", u)],
 query_type="howto_procedure", note="assigned numeric_policy but source has no numeric policy")

u = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/huf-account-opening-offline"
add("s066", "can I add a nominee to an HUF demat account?", [
 ("As per CDSL guidelines, the nomination facility is available only for individual demat accounts.", "the nomination facility is available only for individual demat accounts.", u),
 ("Non-individual account holders cannot add a nominee.", "Non-individual account holders cannot add a nominee.", u)],
 query_type="factual_lookup")

u = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/non-individualcommodityaccount"
add("s067", "how long does it take to add commodities to a non-individual account that already has equity?", [
 ("Opening a non-individual commodity account takes up to 5 working days.", "Up to 5 working days", u),
 ("Adding a commodity segment to a non-individual account requires a segment addition form signed by the authorised person or Karta.", "Segment addition form signed by the authorised person/Karta.", u)],
 time_sensitive=True)

u = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/ancestral-pan"
add("s068", "What is an ancestral PAN for an HUF?", [
 ("An ancestral PAN is issued to a Hindu Undivided Family (HUF) that spans multiple generations and holds inherited assets.", "An ancestral PAN is issued to a Hindu Undivided Family (HUF) that spans multiple generations and holds inherited assets.", u),
 ("An ancestral HUF comes into existence through inheritance from ancestors.", "An ancestral HUF comes into existence through inheritance from ancestors", u),
 ("A newly created HUF is formed by an individual with their spouse and children.", "a newly created HUF, which an individual forms with their spouse and children.", u)],
 query_type="definition_concept")

u = "https://zerodha.com/open-account/nri"
add("s069", "Who is eligible to open an NRI demat account?", [
 ("An NRI demat account can be opened by an Indian citizen or a Person of Indian Origin (PIO) living outside India for more than 182 days.", "You can open one if you are an Indian citizen or a Person of Indian Origin (PIO) living outside India for more than 182 days.", u),
 ("An NRI demat account lets the holder hold and trade Indian shares, mutual funds and IPOs while living abroad.", "An NRI demat account lets you hold and trade Indian shares, mutual funds and IPOs while you live abroad.", u)],
 query_type="factual_lookup")

u = S + "account-opening/company-partnership-and-huf-account-opening/llp/articles/charges-llp"
add("s070", "what's the maintenance charge for an LLP account, and is it charged every quarter?", [
 ("The AMC for an LLP account is ₹250 + 18% GST every three months starting from the account opening date.", "₹250 + 18% GST every three months starting from the account opening date.", u),
 ("The account opening charge for an LLP account is ₹500.", "₹500", u),
 ("Call and trade services for an LLP account cost ₹50 + 18% GST per order placed by the dealer.", "₹50 + 18% GST per order placed by the dealer at Zerodha.", u)],
 time_sensitive=True)

u = S + "account-opening/company-partnership-and-huf-account-opening/huf/articles/death-of-the-karta"
add("s071", "my father was the karta and passed away, what extra papers are needed if the new karta is a woman?", [
 ("If the new Karta is female, a self-declaration form must be submitted.", "Self-declaration form", u),
 ("If the new Karta is female, a No Objection Certificate (NOC) signed by the co-parceners or members must be submitted.", "No Objection Certificate (NOC) signed by the co-parceners or members.", u),
 ("If the new Karta is female, an undertaking by the Karta and Coparceners of the HUF must be submitted.", "Undertaking by Karta and Coparceners of HUF", u)],
 query_type="howto_procedure")

u = S + "account-opening/company-partnership-and-huf-account-opening/company/articles/trading-account-for-pms-aif-fpi"
add("s072", "How long does it take to open a PMS, AIF or FPI trading account, and what is the fee?", [
 ("A PMS/AIF/FPI account requires a cheque of ₹500 in favour of Zerodha Broking Limited.", "a cheque of ₹500 in favour of Zerodha Broking Limited", u),
 ("A PMS/AIF/FPI account is opened within 3 working days after Zerodha receives the documents.", "Your account will be opened within 3 working days after Zerodha receives your documents.", u)],
 time_sensitive=True)

u = S + "account-opening/company-partnership-and-huf-account-opening/partnership/articles/what-is-the-brokerage-and-charges-to-open-a-partnership-account-at-zerodha"
add("s073", "What brokerage does a partnership account pay on equity delivery, and what is the DP charge?", [
 ("For a partnership account, equity delivery brokerage is ₹20 per executed order or 0.1% of turnover, whichever is lower.", "Equity delivery: ₹20 per executed order or 0.1% of turnover, whichever is lower.", u),
 ("The DP charge for a partnership account is ₹13 (₹9.50 Zerodha charges + ₹3.50 CDSL charges) + 18% GST.", "₹13 (₹9.50 Zerodha charges + ₹3.50 CDSL charges) + 18% GST.", u),
 ("If the account has a negative balance, a brokerage of ₹40 per executed order is charged instead of ₹20 when placing an F&O order.", "a brokerage of ₹40 per executed order will be charged instead of ₹20", u)],
 time_sensitive=True)

import json
with open('/workspace/zerodha_rag/golden/work/gen_batch4.json', 'w', encoding='utf-8') as f:
    json.dump(C, f, ensure_ascii=False, indent=1)
print(len(C))

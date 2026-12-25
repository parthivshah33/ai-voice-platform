# -*- coding: utf-8 -*-
# Phase 3 generation, batch 7 (s127-s142) + unanswerable candidates.
S = "https://support.zerodha.com/category/"
C = []
def add(sid, query, statements, time_sensitive=False, query_type=None, style=None, note=None):
    C.append(dict(source_id=sid, query=query, statements=[dict(text=t, quote=q, url=u) for (t, q, u) in statements],
                  time_sensitive=time_sensitive, query_type_override=query_type, style_override=style, gen_note=note))

u = S + "console/segments/segment-addition/articles/segments-enabled"
add("s127", "I can't find where my active trading segments are listed on the Kite app", [
 ("On the Kite app, active segments are checked by tapping on the Client ID and then on Profile.", "Tap on the _Client ID._", u),
 ("Clicking on any active segment redirects to Console, where the segment can be disabled using the Kill switch.", "you will be redirected to Console, where you can disable them using the  Kill switch  feature.", u)])

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/pis-account-mapping-to-zerodha-account"
add("s128", "my PIS account is already mapped to another broker, can I still link it to Zerodha?", [
 ("Only one broker can be mapped to each PIS account.", "only one broker can be mapped to each PIS account.", u),
 ("If a PIS account is already mapped to another broker, the same account cannot be directly mapped to Zerodha.", "you cannot directly map the same account to Zerodha.", u),
 ("NRIs who want to trade with multiple brokers can use a PIS extension account with select banks.", "you can use a PIS extension account with select banks that offer this facility.", u),
 ("IDFC Bank, Yes Bank and Kotak Mahindra Bank do not offer PIS extension accounts.", "Banks that do not offer PIS extension accounts:", u)])

u = S + "account-opening/nri-account-opening/process-nri/articles/what-are-nre-and-nro-accounts-and-is-it-mandatory-to-open-a-nri-account"
add("s129", "Can I move money from my NRO account to my NRE account?", [
 ("Funds cannot be transferred from an NRO account to an NRE account.", "Funds cannot be transferred from an NRO account to an NRE account.", u),
 ("Funds can be transferred from an NRE account to an NRO account.", "Funds can be transferred from an NRE account to an NRO account.", u)])

u = S + "account-opening/nri-account-opening/process-nri/articles/nri-notarised-documents"
add("s130", "check KYC status NRI", [
 ("KYC status can be checked by clicking on KYC inquiry, entering the PAN and captcha, and clicking Submit.", "Click on KYC inquiry.", u),
 ("The KRA and KYC Status column identifies the KYC Registration Agency (KRA) where the KYC is registered.", "Check the KRA and KYC Status column to identify the KYC Registration Agency (KRA) where your KYC is registered.", u),
 ("If the KYC status shows validated or registered, the KYC is up to date.", "If the KYC status shows validated/registered, your KYC is up to date.", u)],
 query_type="howto_procedure")

u = S + "account-opening/nri-account-opening/process-nri/articles/what-is-the-procedure-for-a-foreign-national-to-open-an-account-at-zerodha"
add("s131", "I am a foreign national living in a greylisted country, can I open a Zerodha account?", [
 ("Foreign nationals living in greylisted countries can open an account only after approval by Zerodha's compliance team.", "Foreign nationals living in greylisted countries can open an account only after Zerodha's compliance team's approval.", u),
 ("Foreign nationals living in blacklisted countries cannot open an account with Zerodha.", "Foreign nationals living in blacklisted countries, as per the list, cannot open an account with Zerodha.", u)])

u = S + "account-opening/nri-account-opening/pis-non-pis/articles/hdfc-enet-form-cbx"
add("s132", "My HDFC E-Net form was rejected, what could be the reason?", [
 ("HDFC Bank rejects the E-Net form if the name and signature do not match HDFC Bank's records.", "HDFC Bank will reject your form if these details don't match.", u),
 ("The name and signature on the E-Net form must match HDFC Bank's records exactly.", "Ensure all your details match HDFC Bank's records exactly", u)])

u = "https://zerodha.com/marketintel/bulletin/464477/surveillance-measure-on-scrips-december-2026"
add("s133", "why can't I see some of my shares on kite except on Mondays?", [
 ("Shares under surveillance may not be visible on Kite on days other than Mondays, but can be checked on Console.", "The shares held by you will not be visible on Kite on days other than Mondays but you can check them on Console.", u),
 ("Scrips under GSM Stage III are permitted for trading only once a week.", "Scrips will be permitted for trading only once a week (Every Monday or the 1st trading day of the week)", u),
 ("Scrips under ESM Stage II are under the Trade to Trade category with a price band of 2%.", "Scrips will be under Trade to Trade category with a price band of 2%", u)],
 time_sensitive=True)

u = "https://zerodha.com/terms-and-conditions"
add("s134", "Contract note timing", [
 ("Zerodha sends an electronic contract note by email within 24 hours of the trade, subject to receipt of files from the Exchange.", "This shall be sent within 24 hours of the trade, subject to receipt of files from the Exchange.", u),
 ("Errors in contract notes must be notified to Zerodha in writing by email within 24 hours of receipt.", "Any such discrepancies shall be notified by the Client to Zerodha in writing by email within 24 hours of receipt", u)],
 time_sensitive=True, query_type="numeric_policy")

u = "https://zerodha.com/privacy-policy"
add("s135", "Personal data copy request", [
 ("Under Regulation 5 of the IT Rules, 2011, Zerodha is obliged to provide every registered user a readable copy of the personal information provided.", "Zerodha is obliged to provide every registered user of Zerodha with a readable copy of the personal information you have provided us.", u),
 ("Zerodha collects Personal Information only when the user voluntarily uses Zerodha's services or opens an account.", "We collect Personal Information from you only when you voluntarily use the services provided by Zerodha", u)],
 query_type="factual_lookup")

u = "https://zerodha.com/marketintel/disclosures"
add("s136", "Platform issues history", [
 ("On 6 July 2026, some users experienced intermittent issues while adding funds via the UPI intent flow.", "Some of our users experienced intermittent issues while adding funds via UPI intent flow", u),
 ("On 3 February 2026, there were intermittent issues with fetching margins in the Kite order window and loading the positions page.", "there were intermittent issues with fetching margins in the Kite order window, loading the positions page", u)],
 time_sensitive=True, query_type="factual_lookup")

u = "https://zerodha.com/about/philosophy"
add("s137", "Does Zerodha track or profile its users?", [
 ("Zerodha does not engage in tracking, profiling, and user engagement practices.", "Tracking, profiling, and user \"engagement\" are standard practices globally", u)],
 query_type="factual_lookup", note="quote is a heading; statement support is weak, critic should check")

u = S + "account-opening/nri-account-opening/process-nri/articles/address-change-nri-account"
add("s138", "NRI address update", [
 ("An NRI address change costs ₹25 + 18% GST, debited from the Zerodha account.", "₹25 + 18% GST, debited from your Zerodha account.", u),
 ("Zerodha processes an NRI address change within 3 working days of receiving the documents.", "Zerodha processes the request within 3 working days of receiving the documents", u)],
 time_sensitive=True, query_type="numeric_policy")

u = S + "account-opening/nri-account-opening/process-nri/articles/convert-nri-to-resident-account"
add("s139", "Moving back to India account conversion", [
 ("Converting an NRI account to a resident account requires an account modification form.", "Account modification form sample copy", u),
 ("Converting an NRI account to resident requires a self-attested PAN copy.", "PAN copy (Self-attested).", u),
 ("Indian address proof for the conversion can be a driving licence, passport, voter ID, or masked Aadhaar.", "Driving licence, passport, voter ID, or  masked Aadhaar.", u)],
 query_type="howto_procedure")

u = S + "account-opening/nri-account-opening/process-nri/articles/immigration-document-for-nri"
add("s140", "I came into India through the eGates and there's no stamp in my passport, what can I submit instead?", [
 ("NRIs who entered India using the eGates without a physical stamp can upload the FTI-TTP approval email.", "The official email confirming your Trusted Traveller status.", u),
 ("A recent boarding pass or air ticket that clearly shows the arrival date can be uploaded as proof of travel.", "A recent boarding pass or air ticket that clearly shows your arrival date.", u),
 ("Travel details or history can be downloaded from the portal records.", "Download your travel details or history by logging into the", u)])

u = "https://zerodha.com/open-account/huf"
add("s141", "HUF tax", [
 ("A HUF is treated as a separate tax entity with its own PAN.", "A HUF is treated as a separate tax entity with its own PAN", u),
 ("Income and capital gains from HUF investments are taxed separately from the individual members' income.", "the income and capital gains from HUF investments are taxed separately from the individual members' income", u)],
 query_type="factual_lookup")

u = S + "account-opening/nri-account-opening/process-nri/articles/nri-proof-attestation-rupeeflo"
add("s142", "notarising documents as an NRI", [
 ("If the NRI's country is not supported by Rupeeflo, documents must be notarised by an authority such as the Indian embassy or a public notary.", "you must get your documents notarised by any one of the following authorities:", u),
 ("The attesting authority should affix a verified with original stamp and mention their name, designation, signature, and date.", "The attesting authority should affix a \"verified with original\" stamp", u),
 ("Zerodha has partnered with Rupeeflo to assist NRIs with attesting or notarising documents.", "Zerodha has partnered with to assist NRIs with attesting or notarising documents.", u)],
 query_type="howto_procedure")

import json
with open('/workspace/zerodha_rag/golden/work/gen_batch7.json', 'w', encoding='utf-8') as f:
    json.dump(C, f, ensure_ascii=False, indent=1)
print(len(C))

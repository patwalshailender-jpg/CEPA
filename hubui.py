"""Screens for the eight cards that were guide-only (G11, T8, B2, B8, B13, B15, B16, B17).

All figures and rules come from hubtools.py, where each line names the official page it was read on (15 Dec 2026).
The tools never set a number: the EPCG tool multiplies the duty saved that the user types.
"""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

import flowui
import hubtools as H

AS_OF = "15 Dec 2026"


def guard(fn):
    """A card must never show a traceback: on any error it shows a short note and the rest of the page keeps working."""
    import functools, logging

    @functools.wraps(fn)
    def wrapper(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as e:  # noqa: BLE001
            if any(c.__name__ in ("ScriptControlException", "RerunException", "StopException") for c in type(e).__mro__):
                raise
            logging.getLogger("cepa").exception("card failed: %s", fn.__name__)
            st.info("This card could not be loaded right now. The rest of the app is not affected. Please refresh the page; if it stays like this, use the report box in Sources and help.")
            try:
                if st.query_params.get("debug") == "1":
                    st.exception(e)
            except Exception:  # noqa: BLE001
                pass
    return wrapper


def _src(label: str, url: str) -> None:
    if url:
        st.caption(f"Source: [{label}]({url})")


def _note(text: str, kind: str = "info") -> None:
    st.markdown(f'<div class="note {kind}">{html.escape(text)}</div>', unsafe_allow_html=True)


def _steps(rows) -> None:
    for i, row in enumerate(rows, 1):
        title, text, url = row[0], row[1], row[2]
        st.markdown(f"**{i}. {title}**")
        st.write(text)
        if url:
            st.caption(f"Source: [{url.split('/')[2].replace('www.', '')}]({url})")


# ------------------------------------------------------------------------------------------------ G11
@guard
def render_g11(direction: str) -> None:
    st.markdown("#### G11  Pharmaceutical and medical device approval: step by step")
    _note(f"Import approvals are different from the CEPA fast-track in the G11 guide below. Steps below were read on official pages on {AS_OF}. Fees and timelines that were not on a page are not shown.")
    importing_to = "India" if direction == "Oman to India" else "Oman"
    st.caption(f"Direction selected: {direction}. Showing the steps for importing into {importing_to} first; the other side is in the second tab.")
    t_in, t_out = st.tabs(["Importing into India", "Importing into Oman"]) if importing_to == "India" else st.tabs(["Importing into Oman", "Importing into India"])
    for tab, side in ((t_in, importing_to), (t_out, "Oman" if importing_to == "India" else "India")):
        with tab:
            data = H.PHARMA_INDIA if side == "India" else H.PHARMA_OMAN
            kinds = list(data)
            kind = st.radio("What are you importing?", kinds, horizontal=True, key=f"g11_kind_{side}")
            _steps(data[kind])
            if side == "Oman":
                _note(H.PHARMA_OMAN_CAUTION, "")


# ------------------------------------------------------------------------------------------------ T8
@guard
def render_t8(direction: str) -> None:
    st.markdown("#### T8  Export benefits finder")
    _note(f"India side: EPCG (Export Promotion Capital Goods) from Foreign Trade Policy 2023 chapter 5. Oman side: benefits in zones under Royal Decree 38/2025. Read on {AS_OF}. Demonstration only.")
    tab_in, tab_om = st.tabs(["India: EPCG calculator", "Oman: zone benefits"])
    with tab_in:
        st.markdown("**How much export obligation will an EPCG authorisation carry?**")
        names = {k: v["label"] for k, v in H.EPCG_CASES.items()}
        case = st.selectbox("Which case applies?", list(names), format_func=lambda k: f"{names[k]} ({H.EPCG_CASES[k]['factor']} times)", key="t8_case")
        duty = st.number_input("Duty, taxes and cess saved on the capital goods (Rs)", min_value=0.0, value=0.0, step=100000.0, key="t8_duty")
        res = H.epcg_obligation(duty, case)
        flowui.tiles([("Factor", f"{res['factor']:g} times", res["paragraph"]),
                      ("Specific export obligation (Rs)", f"{res['specific_eo']:,.2f}", "Duty saved x factor"),
                      ("Minimum in first 4 years (Rs)", f"{res['block1_minimum']:,.2f}", "50% of the specific obligation"),
                      ("Early fulfilment (Rs)", f"{res['early_fulfilment_75pct']:,.2f}", "75% of the specific obligation, FTP 5.09")])
        st.caption(f"{res['paragraph']}: {res['note']}")
        st.caption("You type the duty saved; the tool only multiplies it by the factor in the policy. Only one reduction applies to one authorisation. Check the amount against the authorisation on the DGFT portal.")
        order = ["What it allows", "Who may apply", "Validity of the authorisation", "Actual user condition", "Average export obligation", "Blocks", "Early fulfilment", "Only one reduction", "GST on exports"]
        notes = dict(H.EPCG_NOTES)
        tone = {"Only one reduction": "warn", "Actual user condition": "warn", "Validity of the authorisation": "warn", "GST on exports": "navy"}
        steps = [dict(title=k, body=notes[k], tone=tone.get(k, "")) for k in order if k in notes]
        steps += [dict(title=k, body=v, tone="") for k, v in notes.items() if k not in order]
        steps[0]["src"] = ("FTP 2023 Chapter 5 (DGFT)", H.U["ftp5"])
        if len(steps) > 1:
            steps[1]["src"] = ("Apply for EPCG (DGFT portal)", H.U["epcg_portal"])
        flowui.lane("India: EPCG step by step", "Foreign Trade Policy 2023, chapter 5", steps, head="india", wide=True)
        st.caption("Other India schemes (Advance Authorisation, duty drawback, RoDTEP, RoSCTL) are in the T8 guide in the CEPA Library tab.")
    with tab_om:
        st.markdown("**Benefits for an enterprise in an Omani special economic zone or free zone**")
        steps = []
        for ben, txt, art in H.OMAN_ZONE_BENEFITS:
            steps.append(dict(title=f"{ben} ({art})", body=txt, tone="ok" if ben in ("Income tax", "Customs on exports", "Profit transfer", "Ownership") else ""))
        steps[0]["src"] = ("Royal Decree 38/2025 (OPAZ, English)", H.U["rd38"])
        flowui.lane("Oman: special economic zone and free zone benefits", "Royal Decree 38/2025", steps, head="oman", wide=True, arrows=False, numbered=False)
        st.caption(H.OMAN_ZONE_NOTE)


# ------------------------------------------------------------------------------------------------ B2
@guard
def render_b2(direction: str) -> None:
    st.markdown("#### B2  Starting a business: Oman closed-activity checker and India incorporation steps")
    t_om, t_in = st.tabs(["Oman: is my activity closed to foreign investors?", "India: incorporation (SPICe+)"])
    with t_om:
        df = H.load_closed_activities()
        _note(H.CLOSED_NOTE)
        q = st.text_input("Type an activity in English or Arabic, or a code", key="b2_q", placeholder="for example: honey, عسل or 472108")
        if q.strip():
            hit = H.closed_activity_search(q, df)
            if hit.empty:
                _note("No closed activity matches that text. This does not mean the activity is open: the activity may need a licence, or may be described differently. Check with the Ministry of Commerce, Industry and Investment Promotion.", "warn")
            else:
                st.markdown(f"**{len(hit)} match(es):** these are closed to foreign investment.")
                st.dataframe(hit.rename(columns={"no": "No.", "code": "Code", "activity_arabic": "Activity (Arabic, official text)", "activity_english_gloss": "Activity (English, convenience)", "decision": "Decision"}),
                             width="stretch", hide_index=True)
        with st.expander(f"Show the full list ({len(df)} activities)"):
            st.dataframe(df.rename(columns={"no": "No.", "code": "Code", "activity_arabic": "Activity (Arabic, official text)", "activity_english_gloss": "Activity (English, convenience)", "decision": "Decision"}),
                         width="stretch", hide_index=True)
        for lab, k in (("Decision 209/2020", "closed_209"), ("Decision 364/2023", "closed_364"), ("Decision 435/2024", "closed_435")):
            _src(lab + " (Qanoon.om)", H.U[k])
        st.caption("Qanoon.om is not an official source of law; the Official Gazette is. The Gazette issues are linked from each decision page.")
    with t_in:
        _steps(H.INDIA_INC_STEPS)
        st.caption(H.INDIA_INC_NOTE)


# ------------------------------------------------------------------------------------------------ B8
@guard
def render_b8(direction: str) -> None:
    st.markdown("#### B8  Customs valuation and transfer pricing alerts")
    _note(f"Questions to ask before you file a bill of entry or set an intra-group price. Rules read on {AS_OF}. Demonstration only, not tax advice.")
    t1, t2, t3 = st.tabs(["India customs value", "Oman customs value", "Transfer pricing and treaty"])
    with t1:
        st.markdown("**Answer yes or no. Each answer shows the rule that applies.**")
        for i, (q, ans, rule) in enumerate(H.VALUATION_ALERTS):
            if st.checkbox(q, key=f"b8_q{i}"):
                st.markdown(f'<div class="note warn"><b>{html.escape(rule)}:</b> {html.escape(ans)}</div>', unsafe_allow_html=True)
        with st.expander("Order of the valuation methods (Customs Valuation Rules 2007)"):
            st.dataframe(pd.DataFrame(H.VALUATION_METHODS_INDIA, columns=["Rule", "Method", "Condition"]), width="stretch", hide_index=True)
        with st.expander("What is added to the price (rule 10)"):
            st.dataframe(pd.DataFrame(H.VALUATION_ADDITIONS_INDIA, columns=["Addition", "Rule"]), width="stretch", hide_index=True)
            st.caption("Rule 10(4): nothing is added to the price except as this rule provides.")
        _src("Customs Valuation (Determination of Value of Imported Goods) Rules 2007 (CBIC)", H.U["cv_rules"])
    with t2:
        for title, text in H.VALUATION_OMAN:
            st.markdown(f"**{title}.** {text}")
        _src("Oman draft customs valuation law filed with the WTO", H.U["oman_cv"])
    with t3:
        st.markdown("**Oman: arm's length rule**")
        for title, text, url in H.TP_OMAN:
            st.markdown(f"**{title}.** {text}")
        _src("Oman Income Tax Law, English text (Tax Authority portal)", H.U["oman_itl"])
        st.markdown("**India-Oman tax treaty: royalties and technical fees**")
        for title, text, url in H.DTAA_NOTES:
            st.markdown(f"**{title}.** {text}")
            _src("Official page", url)
        st.caption("India's transfer pricing rules under the Income-tax Act 2025 (sections 161 and 165) are in the B8 guide below.")


# ------------------------------------------------------------------------------------------------ B13, B15, B16, B17
@guard
def render_gi(direction: str) -> None:
    st.markdown("#### B13, B15, B16, B17  Geographical indications (GI)")
    _note(f"India: {len(H.load_india_gi())} entries from the IP India list dated {H.INDIA_GI_LIST_DATE}. Oman: one GI found on official pages. The list is older than today, so confirm on the Registry before relying on it.")
    df = H.load_india_gi()
    t13, t15, t16, t17 = st.tabs(["B13 Directory", "B15 Tag checker", "B16 Export guide", "B17 Registration guide"])
    with t13:
        c1, c2, c3 = st.columns(3)
        origin = c1.selectbox("Source", ["Indian GI", "Foreign GI registered in India", "All"], key="gi_origin")
        cats = ["All"] + sorted(df["category"].unique())
        cat = c2.selectbox("Category", cats, key="gi_cat")
        view = df if origin == "All" else df[df["origin"] == origin]
        states = ["All"] + sorted(view["state_or_country"].unique())
        st_ = c3.selectbox("State or country", states, key="gi_state")
        q = st.text_input("Search by name", key="gi_q")
        if cat != "All":
            view = view[view["category"] == cat]
        if st_ != "All":
            view = view[view["state_or_country"] == st_]
        if q.strip():
            view = view[view["name"].str.contains(q.strip(), case=False, regex=False)]
        st.caption(f"{len(view)} of {len(df)} entries")
        st.dataframe(view[["name", "category", "state_or_country", "application_no"]].rename(columns={"name": "GI", "category": "Category", "state_or_country": "State or country", "application_no": "Application no."}),
                     width="stretch", hide_index=True, height=360)
        st.markdown("**Oman**")
        for e in H.OMAN_GI:
            st.markdown(f"**{e['name']}.** {e['status']}")
            for lab, url in e["sources"]:
                _src(lab, url)
        st.caption(H.OMAN_GI_NOTE)
        _src("IP India: registered GIs (list dated 7 Jan 2026)", H.U["gi_list"])
        _src("IP India: authorised users registered", H.U["gi_users"])
    with t15:
        st.markdown("**Is this name on the IP India list?**")
        q = st.text_input("Product or GI name", key="gic_q", placeholder="for example: Darjeeling Tea, Basmati, Omani frankincense")
        if q.strip():
            res = H.gi_check(q, df)
            kind = {"listed": "good", "close": "info", "oman": "good", "not_found": "warn"}.get(res["verdict"], "info")
            _note(res["message"], kind)
            if not res["rows"].empty:
                st.dataframe(res["rows"][["name", "category", "state_or_country", "origin", "score"]].rename(columns={"name": "GI", "category": "Category", "state_or_country": "State or country", "origin": "Source", "score": "Match %"}),
                             width="stretch", hide_index=True)
            if res["verdict"] == "oman":
                for lab, url in res["oman"]["sources"]:
                    _src(lab, url)
        st.link_button("IP India GI application status search", H.U["gi_status"], width="stretch")
        st.caption("A match means the name appears in the list read. Listing is not a check of who may use the name; authorised users are in Part B of the register.")
    with t16:
        _steps(H.GI_EXPORT_STEPS)
    with t17:
        st.markdown("**India: registering a GI**")
        _steps(H.GI_INDIA_STEPS)
        _note(H.GI_INDIA_FEE_NOTE, "warn")
        _src("Form GI-1 (IP India)", H.U["gi_form1"])
        _src("Application filing guidelines (IP India)", H.U["gi_guidelines"])
        st.markdown("**Oman: protecting a GI**")
        _steps(H.GI_OMAN_STEPS)

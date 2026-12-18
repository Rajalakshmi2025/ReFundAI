
import asyncio
import streamlit as st

from src.agent.graph import build_graph, load_tools, run_request
from src.config import get_llm, new_session_id


# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="ReFundAI | Returns Centre",
    page_icon="📦",
    layout="centered"
)

if "session_id" not in st.session_state:
    st.session_state.session_id = new_session_id()


# ---------------- CUSTOM CSS ----------------

st.markdown("""
<style>

/* GLOBAL BLACK BACKGROUND */

.stApp,
[data-testid="stAppViewContainer"],
[data-testid="stHeader"] {
    background: #000000 !important;
}

[data-testid="stMain"] {
    background: #000000 !important;
}

.block-container {
    max-width: 720px;
    padding-top: 2.5rem;
    padding-bottom: 3rem;
    color: #FFFFFF;
}

/* HEADER */

.brand {
    display: flex;
    align-items: center;
    gap: 14px;
    margin-bottom: 8px;
}

.brand-icon {
    background: #00D6BA;
    color: #000000;
    width: 50px;
    height: 50px;
    border-radius: 14px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 27px;
}

.brand-name {
    font-size: 30px;
    font-weight: 800;
    color: #FFFFFF;
}

.tagline {
    color: #999999;
    font-size: 14px;
    margin-bottom: 32px;
}

/* INTRO CARD */

.request-panel {
    background: #151515;
    border: 1px solid #303030;
    border-radius: 16px;
    padding: 25px;
    margin-bottom: 20px;
}

.panel-title {
    color: #FFFFFF;
    font-size: 24px;
    font-weight: 750;
    margin-bottom: 8px;
}

.panel-subtitle {
    color: #AAAAAA;
    font-size: 14px;
    line-height: 1.7;
}

/* FORM CARD */

div[data-testid="stForm"] {
    background: #151515 !important;
    border: 1px solid #303030 !important;
    border-radius: 16px;
    padding: 25px;
}

/* LABELS */

.stApp label {
    color: #FFFFFF !important;
    font-weight: 600;
}

/* INPUT FIELDS */

div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div,
div[data-baseweb="textarea"] {
    background: #222222 !important;
    border: 1px solid #444444 !important;
    border-radius: 9px !important;
}

div[data-baseweb="input"] input,
div[data-baseweb="textarea"] textarea {
    color: #FFFFFF !important;
    -webkit-text-fill-color: #FFFFFF !important;
}

div[data-baseweb="input"] input::placeholder,
div[data-baseweb="textarea"] textarea::placeholder {
    color: #888888 !important;
    -webkit-text-fill-color: #888888 !important;
}

div[data-baseweb="select"] span {
    color: #FFFFFF !important;
}

/* DROPDOWN */

div[data-baseweb="popover"],
div[role="listbox"] {
    background: #222222 !important;
}

div[role="option"] {
    background: #222222 !important;
    color: #FFFFFF !important;
}

/* BUTTON */

.stFormSubmitButton > button {
    width: 100%;
    height: 49px;
    background: #00D6BA !important;
    color: #000000 !important;
    border: none !important;
    border-radius: 10px;
    font-size: 15px;
    font-weight: 800;
    transition: 0.2s;
}

.stFormSubmitButton > button:hover {
    background: #00BFA6 !important;
    color: #000000 !important;
}

/* RESULT CARD */

.result-panel {
    background: #151515;
    border: 1px solid #303030;
    border-radius: 16px;
    padding: 26px;
    margin-top: 18px;
}

.result-status {
    font-size: 13px;
    font-weight: 800;
    letter-spacing: 1px;
    margin-bottom: 14px;
}

.result-heading {
    color: #FFFFFF;
    font-size: 24px;
    font-weight: 750;
    margin-bottom: 10px;
}

.result-order {
    color: #999999;
    font-size: 13px;
    margin-bottom: 20px;
}

.result-reason {
    color: #DDDDDD;
    font-size: 15px;
    line-height: 1.8;
}

.case-box {
    background: #222222;
    border: 1px solid #444444;
    padding: 16px;
    border-radius: 10px;
    margin-top: 22px;
    color: #FFFFFF;
    font-size: 14px;
}

/* FOOTER */

.footer {
    text-align: center;
    color: #777777;
    font-size: 12px;
    margin-top: 38px;
}

/* DIVIDER */

hr {
    border-color: #333333 !important;
}

</style>
""", unsafe_allow_html=True)


# ---------------- HEADER ----------------

st.markdown("""
<div class="brand">
    <div class="brand-icon">📦</div>
    <div class="brand-name">ReFundAI</div>
</div>

<div class="tagline">
    Smart Returns. Trusted Decisions.
</div>
""", unsafe_allow_html=True)


# ---------------- REQUEST FORM ----------------

st.markdown("""
<div class="request-panel">
    <div class="panel-title">Return Centre</div>
    <div class="panel-subtitle">
        Enter your order details and return reason.
        We'll check your request against our return policy.
    </div>
</div>
""", unsafe_allow_html=True)


with st.form("refund_form"):

    order_id = st.text_input(
        "Order ID",
        placeholder="e.g. ORD-1002"
    )

    return_reason = st.selectbox(
        "Reason for return",
        [
            "Damaged product",
            "Wrong item received",
            "Size or fit issue",
            "Product not as described",
            "Missing item",
            "Quality issue",
            "Changed my mind",
            "Other"
        ]
    )

    reason_details = st.text_area(
        "Additional details (Optional)",
        placeholder="Tell us more about the issue...",
        height=85
    )

    submitted = st.form_submit_button(
        "Check Return Eligibility"
    )


# ---------------- PROCESS REQUEST ----------------

if submitted:

    clean_order_id = order_id.strip().upper()

    if not clean_order_id:
        st.error("Please enter your order ID.")

    elif not clean_order_id.startswith("ORD-"):
        st.error("Please enter a valid order ID, such as ORD-1002.")

    else:

        message = (
            f"Please return order {clean_order_id}. "
            f"Reason: {return_reason}. "
            f"Details: {reason_details.strip() or 'No additional details provided.'}"
        )

        async def process():

            tools = await load_tools()

            graph = build_graph(tools, get_llm())

            return await run_request(
                graph,
                message,
                st.session_state.session_id
            )

        try:

            with st.spinner("Checking your return request..."):

                result = asyncio.run(process())

            st.divider()

            order_number = result.get("order_id") or clean_order_id

            ticket_id = result.get("ticket_id")

            if ticket_id is not None:
                case_reference = (
                    f"RF-{int(ticket_id):05d}"
                    if str(ticket_id).isdigit()
                    else f"RF-{ticket_id}"
                )
            else:
                case_reference = "Not available"


            # ---------------- APPROVED ----------------

            if result["decision"] == "approved":

                st.html(f"""
                <div class="result-panel">

                    <div class="result-status"
                         style="color:#00D6A0;">
                        ✓ &nbsp; APPROVED
                    </div>

                    <div class="result-heading">
                        Your return is approved
                    </div>

                    <div class="result-order">
                        Order #{order_number}
                    </div>

                    <div class="result-reason">
                        <b>Reason:</b> Your item meets our return
                        policy requirements. Your return request
                        has been approved successfully.
                    </div>

                    <div class="case-box">
                        <b>Case reference:</b> {case_reference}
                    </div>

                </div>
                """)


            # ---------------- UNDER REVIEW ----------------

            else:

                st.html(f"""
                <div class="result-panel">

                    <div class="result-status"
                         style="color:#F4B942;">
                        ● &nbsp; UNDER REVIEW
                    </div>

                    <div class="result-heading">
                        Your request needs further review
                    </div>

                    <div class="result-order">
                        Order #{order_number}
                    </div>

                    <div class="result-reason">
                        <b>Reason:</b> Your item is not eligible
                        for automatic approval under our current
                        return policy. Our support team will review
                        your request and assist you.
                    </div>

                    <div class="case-box">
                        <b>Case reference:</b> {case_reference}
                    </div>

                </div>
                """)


        except Exception as e:

            st.error(
                "We couldn't process your request right now. "
                "Please try again later."
            )

            print(f"ERROR: {e}", flush=True)


# ---------------- FOOTER ----------------

st.markdown("""
<div class="footer">
    © ReFundAI · Smart Returns. Trusted Decisions.
</div>
""", unsafe_allow_html=True)

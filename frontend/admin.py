import streamlit as st
from api import get_api, put_api

STATUS_LIST = ["paid", "processing", "shipped", "delivered", "cancelled"]
ROLE_LIST = ["user", "sales_person", "admin"]


def show_admin_dashboard():
    st.header("Admin Dashboard")

    tab1, tab2, tab3 = st.tabs(["Sales Stats", "All Orders", "Manage Users"])

    with tab1:
        ok, res = get_api("/api/admin/stats")
        if not ok:
            st.error(res)
        else:
            stats = res.get("stats", {})
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Total Sales", f"Rs. {stats.get('total_sales', 0):,.2f}")
            c2.metric("Orders", stats.get("total_orders", 0))
            c3.metric("Products", stats.get("total_products", 0))
            c4.metric("Users", stats.get("total_users", 0))

            st.subheader("Orders by Status")
            by_status = stats.get("orders_by_status", {})
            if by_status:
                st.json(by_status)
            else:
                st.info("No orders yet.")

    with tab2:
        ok_o, o_res = get_api("/api/admin/orders")
        if not ok_o:
            st.error(o_res)
        else:
            orders = o_res.get("orders", [])
            if not orders:
                st.info("No orders found.")
            for order in orders:
                with st.container(border=True):
                    c1, c2, c3 = st.columns([2, 2, 1.5])
                    c1.markdown(f"**Order #{order['id']}** | {order['buyer_name']} ({order['buyer_email']})")
                    c2.caption(f"Total: Rs. {order['total_amount']:,.2f} | Pay ID: {order['razorpay_payment_id']}")
                    with c3:
                        idx = STATUS_LIST.index(order["status"]) if order["status"] in STATUS_LIST else 0
                        new_status = st.selectbox("Status", STATUS_LIST, index=idx, key=f"st_{order['id']}")
                        if new_status != order["status"]:
                            if st.button("Update", key=f"btn_st_{order['id']}"):
                                ok_u, err_u = put_api(f"/api/admin/orders/{order['id']}/status", json_data={"status": new_status})
                                if ok_u:
                                    st.success("Status updated!")
                                    st.rerun()
                                else:
                                    st.error(err_u)

                    for item in order.get("items", []):
                        st.caption(f"• {item['product_name']} x {item['quantity']} (Rs. {item['subtotal']:,.2f})")

    with tab3:
        ok_u, u_res = get_api("/api/admin/users")
        if not ok_u:
            st.error(u_res)
        else:
            for user in u_res.get("users", []):
                with st.container(border=True):
                    c1, c2, c3 = st.columns([2.5, 1.5, 1.2])
                    c1.markdown(f"**{user['name']}**\n\n{user['email']}")
                    with c2:
                        idx = ROLE_LIST.index(user["role"]) if user["role"] in ROLE_LIST else 0
                        new_role = st.selectbox("Role", ROLE_LIST, index=idx, key=f"role_{user['id']}")
                    with c3:
                        st.write("")
                        if st.button("Save", key=f"save_r_{user['id']}", disabled=(new_role == user["role"])):
                            ok_r, err_r = put_api(f"/api/admin/users/{user['id']}/role", json_data={"role": new_role})
                            if ok_r:
                                st.success("Role updated!")
                                st.rerun()
                            else:
                                st.error(err_r)

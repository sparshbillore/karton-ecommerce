import React, { useEffect, useMemo, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import { useSelector } from "react-redux";
import api from "../api";
import Loader from "../components/Loader";
import Message from "../components/Message";

function CheckoutSuccess() {
  const location = useLocation();
  const sessionId = useMemo(() => {
    const params = new URLSearchParams(location.search);
    return params.get("session_id");
  }, [location.search]);

  const { userInfo } = useSelector((state) => state.userLogin);
  const [state, setState] = useState({
    loading: true,
    error: null,
    data: null,
  });

  useEffect(() => {
    const loadSession = async () => {
      if (!sessionId) {
        setState({
          loading: false,
          error: "Missing checkout session. Please contact support.",
          data: null,
        });
        return;
      }

      if (!userInfo) {
        setState({
          loading: false,
          error: "Please sign in to review your order.",
          data: null,
        });
        return;
      }

      try {
        const { data } = await api.get("/checkout/session-status/", {
          params: { session_id: sessionId },
          headers: {
            Authorization: `Bearer ${userInfo.token}`,
          },
        });

        setState({ loading: false, error: null, data });
      } catch (err) {
        setState({
          loading: false,
          error:
            err.response?.data?.detail ||
            "We confirmed the payment but could not load the order. Please check your orders tab.",
          data: null,
        });
      }
    };

    loadSession();
  }, [sessionId, userInfo]);

  if (state.loading) {
    return <Loader />;
  }

  return (
    <div className="py-4">
      {!state.error && (
        <Message variant="success">
          Payment confirmed! We&apos;ve emailed your receipt.
        </Message>
      )}

      {state.error && <Message variant="danger">{state.error}</Message>}

      {state.data?.order ? (
        <div className="mt-4">
          <p>
            Order <strong>#{state.data.order.id}</strong>{" "}
            {state.data.order.isPaid ? "is paid" : "is awaiting confirmation"}.
          </p>
          <Link className="btn btn-primary" to={`/order/${state.data.order.id}`}>
            View order details
          </Link>
        </div>
      ) : (
        !state.error && (
          <div className="mt-4">
            <p>
              Your payment looks good. Head back to{" "}
              <Link to="/profile">your orders</Link> to review the details.
            </p>
          </div>
        )
      )}
    </div>
  );
}

export default CheckoutSuccess;
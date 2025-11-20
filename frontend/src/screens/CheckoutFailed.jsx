import React from "react";
import { Link } from "react-router-dom";
import Message from "../components/Message";

function CheckoutFailed() {
  return (
    <div className="py-4">
      <Message variant="danger">
        Payment was cancelled or could not be completed.
      </Message>
      <p className="mt-3">
        You can retry the checkout from your{" "}
        <Link to="/profile">orders page</Link> or contact support if the issue
        persists.
      </p>
    </div>
  );
}

export default CheckoutFailed;


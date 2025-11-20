import { useState } from "react";
import { useSelector } from "react-redux";
import { Button } from "react-bootstrap";
import api from "../api";
import Message from "./Message";

const PayButton = ({ order }) => {
  const { userInfo } = useSelector((state) => state.userLogin);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState(null);

  if (!userInfo || !order?._id) {
    return null;
  }

  const handleCheckout = async () => {
    setError(null);
    setIsProcessing(true);

    try {
      const config = {
        headers: {
          "Content-type": "application/json",
          Authorization: `Bearer ${userInfo.token}`,
        },
      };

      const { data } = await api.post(
        "/checkout/create-checkout-session/",
        {
          orderId: order._id,
        },
        config
      );

      if (data?.url) {
        window.location.href = data.url;
      } else {
        throw new Error("Stripe session URL missing");
      }
    } catch (err) {
      const detail =
        err.response?.data?.detail || err.message || "Unable to start checkout";
      setError(detail);
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <>
      <Button
        type="button"
        variant="primary"
        className="mt-3"
        disabled={isProcessing}
        onClick={handleCheckout}
      >
        {isProcessing ? "Redirecting..." : "Checkout Now"}
      </Button>
      {error && (
        <div className="mt-2">
          <Message variant="danger">{error}</Message>
        </div>
      )}
    </>
  );
};

export default PayButton;
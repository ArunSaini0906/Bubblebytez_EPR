import React from "react";

export default function Button({ label, onClick }) {

  return (
    <button
      onClick={onClick}
      style={{
        padding: "10px 20px",
        borderRadius: "6px",
        backgroundColor: "#2563eb",
        color: "white",
        border: "none",
        cursor: "pointer"
      }}
    >
      {label}
    </button>
  );

}
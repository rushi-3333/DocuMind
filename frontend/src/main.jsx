import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import "./App.css";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <aside style={{background:"#102639",color:"#f1f7fb",padding:"10px 16px",fontSize:"14px",lineHeight:1.5,textAlign:"center",position:"relative",zIndex:2}}><strong>18+ only</strong> · Use a PDF with all personal details removed. Google may review Gemini inputs and responses for training. Do not share sensitive data.</aside>
        <App />
  </React.StrictMode>
);

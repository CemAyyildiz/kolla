import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { Toaster } from "sonner";
import * as Tooltip from "@radix-ui/react-tooltip";
import App from "./App";
import { AuthProvider } from "./auth";
import "@fontsource-variable/archivo/wdth.css";
import "@fontsource-variable/martian-mono/wdth.css";
import "./styles.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <Tooltip.Provider delayDuration={250}>
          <App />
          <Toaster
            position="bottom-right"
            toastOptions={{ unstyled: true, classNames: { toast: "toast", title: "toast-title", description: "toast-desc", icon: "toast-icon" } }}
          />
        </Tooltip.Provider>
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>,
);

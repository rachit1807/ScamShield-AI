const baseUrl = (import.meta.env.VITE_API_URL || "/api").replace(/\/$/, "");

export async function request(path, { body, token, raw = false, ...options } = {}) {
  const isForm = body instanceof FormData;
  const response = await fetch(baseUrl + path, {
    ...options,
    headers: {
      Accept: raw ? "text/csv" : "application/json",
      ...(token ? { Authorization: "Bearer " + token } : {}),
      ...(body !== undefined && !isForm ? { "Content-Type": "application/json" } : {}),
      ...options.headers,
    },
    body: body === undefined || isForm ? body : JSON.stringify(body),
  });

  if (response.status === 204) return null;
  if (response.ok && raw) return response.blob();
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail) ? detail.map((item) => item.msg).join(" ") : detail;
    throw Object.assign(
      new Error(message || "The API could not complete this request. Please try again."),
      { status: response.status },
    );
  }
  if (data === null) throw new Error("The API returned an unexpected response.");
  return data;
}

export const categories = [
  "Phishing",
  "Fake KYC / bank",
  "UPI / payment request",
  "Lottery / prize",
  "Fake job offer",
  "Courier / customs",
  "Electricity / utility bill",
  "Loan app threat",
  "Tech support",
  "Romance / investment",
  "Other",
];

export const samples = [
  {
    label: "Fake KYC alert",
    kind: "message",
    text: "Urgent: renew your KYC today. Share your OTP right now or your account will be blocked.",
  },
  {
    label: "Prize claim",
    kind: "message",
    text: "You won a lucky draw. Pay a processing fee to claim your prize today.",
  },
  {
    label: "Fake job offer",
    kind: "message",
    text: "You were selected without an interview. Pay the registration fee immediately to receive your offer letter.",
  },
  { label: "Example website", kind: "url", text: "https://example.com" },
];

export function saveFile(blob, filename) {
  const url = URL.createObjectURL(blob);
  const link = Object.assign(document.createElement("a"), { href: url, download: filename });
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

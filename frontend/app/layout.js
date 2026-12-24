import { Fraunces, Manrope } from "next/font/google";
import Footer from "../components/Footer";
import Nav from "../components/Nav";
import "./globals.css";

const display = Fraunces({
  subsets: ["latin"],
  variable: "--font-display",
});

const sans = Manrope({
  subsets: ["latin"],
  variable: "--font-sans",
});

export const metadata = {
  title: "DefacePriv — Face and license plate anonymization",
  description: "Automatic face and license plate hiding for KVKK and GDPR",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className={`${display.variable} ${sans.variable}`}>
      <body>
        <Nav />
        {children}
        <Footer />
      </body>
    </html>
  );
}

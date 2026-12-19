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
  title: "DefacePriv — Yüz ve plaka anonimleştirme",
  description: "KVKK ve GDPR için otomatik yüz ve plaka sansürü",
};

export default function RootLayout({ children }) {
  return (
    <html lang="tr" className={`${display.variable} ${sans.variable}`}>
      <body>
        <Nav />
        {children}
        <Footer />
      </body>
    </html>
  );
}

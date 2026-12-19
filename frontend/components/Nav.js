"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

const LINKS = [
  { href: "/", label: "Ana sayfa" },
  { href: "/studio", label: "Stüdyo" },
  { href: "/pipeline", label: "İşlem hattı" },
  { href: "/benchmark", label: "Benchmark" },
];

export default function Nav() {
  const path = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <header className="nav">
      <div className="nav-inner">
        <Link href="/" className="brand" onClick={() => setOpen(false)}>
          <span className="brand-mark">DP</span>
          <span>
            DefacePriv
            <small>KVKK · GDPR</small>
          </span>
        </Link>

        <button className="nav-toggle" onClick={() => setOpen((v) => !v)} aria-label="Menü">
          Menü
        </button>

        <nav className={open ? "nav-links open" : "nav-links"}>
          {LINKS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className={path === item.href ? "active" : ""}
              onClick={() => setOpen(false)}
            >
              {item.label}
            </Link>
          ))}
          <Link href="/studio" className="nav-cta" onClick={() => setOpen(false)}>
            Medya işle
          </Link>
        </nav>
      </div>
    </header>
  );
}

import { useState } from "react";
import { Link, NavLink } from "react-router-dom";
import { Show, UserButton } from "@clerk/react";
import { Menu, X } from "lucide-react";
import { CATEGORIES } from "@/constants/site";
import ThemeToggle from "@/components/ThemeToggle";
import HeaderSearch from "@/components/HeaderSearch";

const links = [{ path: "/", name: "Home", id: "home" }, ...CATEGORIES.map((c) => ({ path: c.path, name: c.short || (c.slug === "mind" ? "Mind" : c.name), id: c.slug })), { path: "/about", name: "About", id: "about" }];

export default function Header() {
  const [open, setOpen] = useState(false);
  const navCls = ({ isActive }) => `nav-link ${isActive ? "is-active" : ""}`;
  return (
    <header className="site-header" data-testid="navbar">
      <div className="wrap header-inner">
        <Link to="/" className="brand" data-testid="nav-brand-link">
          Moonlit Archive <span className="moon">☾</span>
        </Link>
        <nav className="nav-desktop">
          {links.map((l) => (
            <NavLink key={l.id} to={l.path} end className={navCls} data-testid={`nav-${l.id}-link`}>{l.name}</NavLink>
          ))}
        </nav>
        <div className="header-actions">
          <HeaderSearch />
          <ThemeToggle />
          <Show when="signed-in">
            <Link to="/admin" className="pill-btn small" data-testid="nav-admin-link">Dashboard</Link>
            <UserButton />
          </Show>
          <Show when="signed-out">
            <Link to="/sign-in" className="nav-link subtle" data-testid="nav-signin-link">Sign in</Link>
          </Show>
          <button className="menu-btn" onClick={() => setOpen(!open)} data-testid="mobile-menu-trigger" aria-label="Menu">
            {open ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>
      {open && (
        <nav className="nav-mobile" data-testid="mobile-menu">
          {links.map((l) => (
            <NavLink key={l.id} to={l.path} end className={navCls} onClick={() => setOpen(false)} data-testid={`mobile-nav-${l.id}-link`}>{l.name}</NavLink>
          ))}
          <Show when="signed-out">
            <NavLink to="/sign-in" className={navCls} onClick={() => setOpen(false)} data-testid="mobile-nav-signin-link">Sign in</NavLink>
          </Show>
        </nav>
      )}
    </header>
  );
}

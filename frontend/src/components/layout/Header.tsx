import { Wind } from 'lucide-react';

export function Header() {
  return (
    <header className="site-header">
      <div className="header-inner">
        <a className="brand" href="#top" aria-label="VAYU home">
          <span className="brand-mark" aria-hidden="true"><Wind size={21} /></span>
          <span><strong>VAYU</strong><small>Clean-air planning for everyday routines</small></span>
        </a>
        <nav className="main-nav" aria-label="Main navigation">
          <a href="#todays-air">Today’s air</a>
          <a href="#your-routine">Your routine</a>
          <a href="#plan-and-impact">Plan &amp; evidence</a>
          <a href="#indoor-actions">Indoor actions</a>
          <a href="#community-and-travel">Community &amp; travel</a>
        </nav>
        <span className="guest-mark">Guest · no login</span>
      </div>
    </header>
  );
}

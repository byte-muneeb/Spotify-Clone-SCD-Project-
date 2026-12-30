import { Link } from "react-router-dom";

const COLUMNS = [
  { heading: "Company", links: ["About", "Jobs", "For the Record"] },
  { heading: "Communities", links: ["For Artists", "Developers", "Advertising", "Investors"] },
  { heading: "Useful links", links: ["Support", "Free Mobile App", "Popular by Country"] },
  { heading: "Spotify Plans", links: ["Premium Individual", "Premium Duo", "Premium Family", "Spotify Free"] },
];

export function SpotifyFooter() {
  return (
    <footer className="sp-footer" aria-label="Spotify footer">
      <div className="sp-footer-grid">
        {COLUMNS.map((col) => (
          <div key={col.heading} className="sp-footer-col">
            <h3>{col.heading}</h3>
            {col.links.map((label) => (
              <Link key={label} to="/browse" className="sp-footer-link">
                {label}
              </Link>
            ))}
          </div>
        ))}
      </div>
      <div className="sp-footer-bottom">
        <span>© 2026 Spotify Web Clone · CSE-301</span>
      </div>
    </footer>
  );
}

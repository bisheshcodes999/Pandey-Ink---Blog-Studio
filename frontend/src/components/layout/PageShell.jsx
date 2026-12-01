import TopBar from "./TopBar";

/** Top bar + a single centered column, for pages without the studio
 * sidebar (My Blogs, Account). */
export default function PageShell({ children }) {
  return (
    <div className="bwa-app">
      <a className="bwa-skip" href="#main">
        Skip to main content
      </a>
      <TopBar />
      <main id="main" className="bwa-page">
        <div className="bwa-main-narrow">{children}</div>
      </main>
    </div>
  );
}

import { FiBookOpen, FiDownload, FiEdit3, FiFolder, FiGlobe, FiSearch } from "react-icons/fi";

const FEATURES = [
    [FiGlobe, "blue", "arXiv search", "find papers and import them with their PDFs in one click"],
    [FiSearch, "purple", "Full-text search", "search inside every PDF you've added at once"],
    [FiBookOpen, "green", "Reading progress", "pick up on the page where you stopped"],
    [FiEdit3, "blue", "Notes", "write notes tied to pages and export them as Markdown"],
    [FiDownload, "purple", "Citations", "copy APA or BibTeX, or export a whole workspace"],
    [FiFolder, "green", "Workspaces", "keep each thesis, course or project separate"],
];

// The left half of the sign-in and sign-up pages: what the app does, for new visitors
function BrandPanel() {
    return (
        <div className="login-brand">
            <div className="brand-badge">
                <span className="dot"></span>
                <span>Free for students and researchers</span>
            </div>

            <h1>Smart Workspace Manager</h1>

            <p className="tagline">
                Your research papers, reading progress and notes in one place. Nothing to install.
            </p>

            <div className="features">
                {FEATURES.map(([Icon, colour, name, text]) => (
                    <div className="feature-item" key={name}>
                        <span className={`icon ${colour}`}><Icon size={18} /></span>
                        <span><strong>{name}</strong>: {text}</span>
                    </div>
                ))}
            </div>

            <a className="demo-link" href="#/shared/demo">See an example workspace, no sign-up needed →</a>

            <p className="privacy-note">
                Your papers and notes are private to your account unless you share a link.
                Delete your account at any time and everything in it is removed.
            </p>
        </div>
    );
}

export default BrandPanel;

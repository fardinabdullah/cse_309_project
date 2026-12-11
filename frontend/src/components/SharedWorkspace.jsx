import { useEffect, useState } from 'react';
import { FiBookOpen, FiExternalLink, FiFileText, FiMessageSquare } from 'react-icons/fi';
import { getShared, sharedPdfUrl } from '../api/shareApi';
import { errorMessage } from '../api/client';
import { STATUS_LABELS } from '../utils/citations';
import '../styles/shared.css';

const known = (value) => (value && value !== 'Unknown' ? value : '');

// A read-only view of a workspace someone shared, or of the public demo. No account needed.
function SharedWorkspace({ token, onCreateAccount }) {
    const [workspace, setWorkspace] = useState(null);
    const [error, setError] = useState('');

    useEffect(() => {
        getShared(token)
            .then(setWorkspace)
            .catch((err) => setError(errorMessage(err, 'Could not open this workspace')));
    }, [token]);

    const papers = workspace?.papers || [];
    const count = (status) => papers.filter((p) => (p.status || 'to_read') === status).length;

    return (
        <div className="shared-page">
            <nav className="shared-nav">
                <span className="shared-brand">Smart Workspace</span>
                <button onClick={onCreateAccount}>Create your free account</button>
            </nav>

            <main className="shared-main">
                {!workspace && !error && (
                    <p className="shared-loading">
                        Loading... The free server can take up to a minute to wake up.
                    </p>
                )}
                {error && <div className="shared-error">{error}</div>}

                {workspace && (
                    <>
                        <header className="shared-header">
                            <span className="shared-badge">
                                {workspace.demo ? 'Demo workspace · read-only' : 'Shared workspace · read-only'}
                            </span>
                            <h1>{workspace.name}</h1>
                            {workspace.description && <p>{workspace.description}</p>}
                            {workspace.owner && <p className="shared-owner">Shared by {workspace.owner}</p>}
                            <div className="shared-counts">
                                <span>{papers.length} papers</span>
                                <span className="status-pill to_read">{count('to_read')} to read</span>
                                <span className="status-pill reading">{count('reading')} reading</span>
                                <span className="status-pill done">{count('done')} done</span>
                            </div>
                        </header>

                        {papers.length === 0 && <p className="shared-loading">No papers here yet.</p>}

                        <div className="shared-papers">
                            {papers.map((paper) => (
                                <SharedPaper key={paper.file_id || paper.doi || paper.title}
                                             paper={paper} token={token} />
                            ))}
                        </div>

                        <section className="shared-cta">
                            <h2>Keep your own reading list like this</h2>
                            <p>
                                Search arXiv and import papers with their PDFs, search inside them,
                                track where you stopped, take notes by page and export citations.
                                Free, nothing to install.
                            </p>
                            <button onClick={onCreateAccount}>Create your free account</button>
                        </section>
                    </>
                )}
            </main>
        </div>
    );
}

function SharedPaper({ paper, token }) {
    const [showAbstract, setShowAbstract] = useState(false);
    const status = paper.status || 'to_read';
    const details = [known(paper.authors), known(paper.year), known(paper.journal)].filter(Boolean);
    const percent = paper.pages && paper.current_page ? Math.round((paper.current_page / paper.pages) * 100) : 0;

    return (
        <article className="shared-paper">
            <div className="shared-paper-top">
                <span className={`status-pill ${status}`}>{STATUS_LABELS[status]}</span>
                {(paper.tags || []).map((tag) => <span className="tag" key={tag}>#{tag}</span>)}
            </div>
            <h3>{known(paper.title) || paper.filename || 'Untitled'}</h3>
            {details.length > 0 && <p className="shared-details">{details.join(' · ')}</p>}

            {paper.pages > 0 && (
                <div className="shared-progress">
                    <div className="shared-bar"><div style={{ width: `${percent}%` }} /></div>
                    <span>
                        {paper.current_page ? `Page ${paper.current_page} of ${paper.pages}` : `${paper.pages} pages, not started`}
                    </span>
                </div>
            )}

            {paper.abstract && (
                <p className="shared-abstract">
                    {showAbstract || paper.abstract.length <= 240 ? paper.abstract : `${paper.abstract.slice(0, 240)}... `}
                    {paper.abstract.length > 240 && (
                        <button className="link-btn" onClick={() => setShowAbstract(!showAbstract)}>
                            {showAbstract ? ' Show less' : 'Read more'}
                        </button>
                    )}
                </p>
            )}

            {paper.notes?.length > 0 && (
                <ul className="shared-notes">
                    {paper.notes.map((note, i) => (
                        <li key={i}>
                            <FiMessageSquare />
                            <span>{note.page && <strong>p. {note.page} </strong>}{note.text}</span>
                        </li>
                    ))}
                </ul>
            )}

            <div className="shared-actions">
                {paper.has_file && (
                    <a href={sharedPdfUrl(token, paper.file_id)} target="_blank" rel="noreferrer">
                        <FiBookOpen /> Open PDF
                    </a>
                )}
                {paper.arxiv_id && (
                    <a href={`https://arxiv.org/abs/${paper.arxiv_id}`} target="_blank" rel="noreferrer">
                        <FiExternalLink /> arXiv
                    </a>
                )}
                {paper.doi && (
                    <a href={`https://doi.org/${paper.doi}`} target="_blank" rel="noreferrer">
                        <FiFileText /> DOI
                    </a>
                )}
            </div>
        </article>
    );
}

export default SharedWorkspace;

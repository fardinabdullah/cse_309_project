import { useMemo, useState } from 'react';
import {
    FiFile, FiUser, FiCalendar, FiBook, FiTrash2, FiEye, FiEdit2, FiStar,
    FiMessageSquare, FiDownload, FiSearch,
} from 'react-icons/fi';
import { deletePaper, updatePaper } from '../../api/paperApi';
import { errorMessage } from '../../api/client';
import { STATUS_LABELS, download, notesToMarkdown, toBibtex } from '../../utils/citations';
import { CiteDialog, PaperEditor } from './PaperDialogs';

const FILTERS = [['all', 'All'], ...Object.entries(STATUS_LABELS), ['favorite', 'Starred']];

const SORTS = {
    added: ['Recently added', (a, b) => (b.uploaded_at || '').localeCompare(a.uploaded_at || '')],
    title: ['Title', (a, b) => (a.title || '').localeCompare(b.title || '')],
    year: ['Year, newest first', (a, b) => (parseInt(b.year) || 0) - (parseInt(a.year) || 0)],
};

const shown = (value, fallback) => (value && value !== 'Unknown' ? value : fallback);

function PaperList({ papers, workspaceId, workspaceName, onPaperDeleted, onPaperClick }) {
    const [deletingId, setDeletingId] = useState(null);
    const [filter, setFilter] = useState('all');
    const [tag, setTag] = useState('');
    const [query, setQuery] = useState('');
    const [sort, setSort] = useState('added');
    const [editing, setEditing] = useState(null);
    const [citing, setCiting] = useState(null);
    const [error, setError] = useState('');

    const counts = useMemo(() => {
        const result = { all: papers.length, favorite: papers.filter((p) => p.favorite).length };
        Object.keys(STATUS_LABELS).forEach((status) => {
            result[status] = papers.filter((p) => (p.status || 'to_read') === status).length;
        });
        return result;
    }, [papers]);

    const tags = useMemo(
        () => [...new Set(papers.flatMap((p) => p.tags || []))].sort((a, b) => a.localeCompare(b)),
        [papers],
    );

    const visible = useMemo(() => {
        const words = query.toLowerCase().trim();
        return papers
            .filter((p) => filter === 'all'
                || (filter === 'favorite' ? p.favorite : (p.status || 'to_read') === filter))
            .filter((p) => !tag || (p.tags || []).includes(tag))
            .filter((p) => !words || [p.title, p.authors, p.journal, ...(p.tags || [])]
                .join(' ').toLowerCase().includes(words))
            .sort(SORTS[sort][1]);
    }, [papers, filter, tag, query, sort]);

    const handleDeletePaper = async (paper, title, e) => {
        e.stopPropagation();
        if (!window.confirm(`Delete "${title}"? Its notes will be deleted too.`)) return;
        setDeletingId(paper.file_id);
        setError('');
        try {
            await deletePaper(workspaceId, paper.file_id);
            onPaperDeleted?.();
        } catch (err) {
            setError(errorMessage(err, 'Failed to delete the paper. Please try again.'));
        } finally {
            setDeletingId(null);
        }
    };

    const toggleStar = async (paper, e) => {
        e.stopPropagation();
        try {
            await updatePaper(workspaceId, paper.file_id, { favorite: !paper.favorite });
            onPaperDeleted?.();
        } catch (err) {
            setError(errorMessage(err, 'Could not update the paper'));
        }
    };

    const exportBibtex = () => {
        const name = (workspaceName || 'papers').replace(/[^\w-]+/g, '_');
        download(`${name}.bib`, visible.map(toBibtex).join('\n\n') + '\n');
    };

    const notedPapers = visible.filter((p) => (p.notes || []).length);

    const exportNotes = () => {
        const name = (workspaceName || 'papers').replace(/[^\w-]+/g, '_');
        download(`${name}-notes.md`, `# Notes: ${workspaceName || 'papers'}\n\n${notesToMarkdown(notedPapers)}`);
    };

    if (!papers || papers.length === 0) {
        return (
            <div className="paper-list-empty">
                <p>No papers yet</p>
                <p className="hint">Upload a PDF, or import one from arXiv or by DOI above</p>
            </div>
        );
    }

    return (
        <div className="paper-list">
            <div className="paper-list-header">
                <h3>Research Papers ({papers.length})</h3>
                <div className="nav-actions">
                    <button className="export-btn" onClick={exportNotes} disabled={!notedPapers.length}
                            title="Download the notes on the papers shown below as Markdown">
                        <FiDownload /> Export notes
                    </button>
                    <button className="export-btn" onClick={exportBibtex} disabled={!visible.length}
                            title="Download the papers shown below as a BibTeX file">
                        <FiDownload /> Export BibTeX
                    </button>
                </div>
            </div>

            <div className="paper-toolbar">
                <div className="paper-filter-input">
                    <FiSearch />
                    <input
                        type="search"
                        placeholder="Filter by title, author, journal or tag"
                        value={query}
                        onChange={(e) => setQuery(e.target.value)}
                    />
                </div>
                <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Sort papers">
                    {Object.entries(SORTS).map(([value, [label]]) => (
                        <option key={value} value={value}>{label}</option>
                    ))}
                </select>
            </div>

            <div className="filter-chips">
                {FILTERS.map(([value, label]) => (
                    <button key={value} className={filter === value ? 'active' : ''} onClick={() => setFilter(value)}>
                        {label} <span>{counts[value]}</span>
                    </button>
                ))}
                {tags.length > 0 && (
                    <select value={tag} onChange={(e) => setTag(e.target.value)} aria-label="Filter by tag">
                        <option value="">Any tag</option>
                        {tags.map((t) => <option key={t} value={t}>#{t}</option>)}
                    </select>
                )}
            </div>

            {error && <div className="list-error">{error}</div>}

            {visible.length === 0 && <p className="no-matches">No papers match these filters.</p>}

            <div className="paper-grid">
                {visible.map((paper) => {
                    const title = shown(paper.title, paper.filename || 'Untitled paper');
                    const status = paper.status || 'to_read';
                    const percent = paper.pages && paper.progress
                        ? Math.round((paper.progress.current_page / paper.pages) * 100) : 0;

                    return (
                        <div key={paper.file_id} className="paper-card" onClick={() => onPaperClick?.(paper)}>
                            <div className="paper-icon"><FiFile size={24} /></div>
                            <div className="paper-info">
                                <div className="paper-badges">
                                    <span className={`status-pill ${status}`}>{STATUS_LABELS[status]}</span>
                                    {paper.arxiv_id && <span className="source-pill">arXiv</span>}
                                    {!paper.has_file && !paper.file_path && <span className="source-pill">No PDF</span>}
                                </div>
                                <h4>{title}</h4>
                                <p className="paper-meta"><FiUser size={14} /> {shown(paper.authors, 'Unknown author')}</p>
                                <p className="paper-meta"><FiCalendar size={14} /> {shown(paper.year, 'Unknown year')}</p>
                                <p className="paper-meta"><FiBook size={14} /> {shown(paper.journal, 'Unknown journal')}</p>
                                {(paper.tags || []).length > 0 && (
                                    <div className="tag-list">
                                        {paper.tags.map((t) => (
                                            <button key={t} className="tag" onClick={(e) => { e.stopPropagation(); setTag(t); }}>
                                                #{t}
                                            </button>
                                        ))}
                                    </div>
                                )}
                                <div className="paper-footer">
                                    {paper.pages > 0 && <span>{paper.pages} pages</span>}
                                    {percent > 0 && <span>{percent}% read</span>}
                                    {(paper.notes || []).length > 0 && (
                                        <span><FiMessageSquare size={12} /> {paper.notes.length}</span>
                                    )}
                                </div>
                                {percent > 0 && (
                                    <div className="mini-progress"><div style={{ width: `${percent}%` }} /></div>
                                )}
                            </div>
                            <div className="paper-actions">
                                <button className={`icon-btn star ${paper.favorite ? 'on' : ''}`}
                                        onClick={(e) => toggleStar(paper, e)}
                                        title={paper.favorite ? 'Remove star' : 'Star this paper'}>
                                    <FiStar size={16} />
                                </button>
                                <button className="icon-btn" title="Open"
                                        onClick={(e) => { e.stopPropagation(); onPaperClick?.(paper); }}>
                                    <FiEye size={16} />
                                </button>
                                <button className="icon-btn" title="Edit details and tags"
                                        onClick={(e) => { e.stopPropagation(); setEditing(paper); }}>
                                    <FiEdit2 size={16} />
                                </button>
                                <button className="icon-btn cite" title="Cite"
                                        onClick={(e) => { e.stopPropagation(); setCiting(paper); }}>
                                    &ldquo;&rdquo;
                                </button>
                                <button className="icon-btn danger" title="Delete"
                                        onClick={(e) => handleDeletePaper(paper, title, e)}
                                        disabled={deletingId === paper.file_id}>
                                    {deletingId === paper.file_id ? '...' : <FiTrash2 size={16} />}
                                </button>
                            </div>
                        </div>
                    );
                })}
            </div>

            {editing && (
                <PaperEditor paper={editing} workspaceId={workspaceId}
                             onClose={() => setEditing(null)} onSaved={() => onPaperDeleted?.()} />
            )}
            {citing && <CiteDialog paper={citing} onClose={() => setCiting(null)} />}
        </div>
    );
}

export default PaperList;

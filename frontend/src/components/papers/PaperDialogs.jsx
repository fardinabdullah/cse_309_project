import { useEffect, useState } from 'react';
import { FiX, FiCopy, FiCheck } from 'react-icons/fi';
import { updatePaper } from '../../api/paperApi';
import { errorMessage } from '../../api/client';
import { STATUS_LABELS, toApa, toBibtex } from '../../utils/citations';

export function Dialog({ title, onClose, children }) {
    useEffect(() => {
        const onKey = (e) => e.key === 'Escape' && onClose();
        window.addEventListener('keydown', onKey);
        return () => window.removeEventListener('keydown', onKey);
    }, [onClose]);

    return (
        <div className="dialog-backdrop" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
            <div className="dialog" role="dialog" aria-modal="true" aria-label={title}>
                <div className="dialog-header">
                    <h3>{title}</h3>
                    <button className="icon-btn" onClick={onClose} aria-label="Close"><FiX /></button>
                </div>
                {children}
            </div>
        </div>
    );
}

const shown = (value) => (value && value !== 'Unknown' ? value : '');

export function PaperEditor({ paper, workspaceId, onClose, onSaved }) {
    const [form, setForm] = useState({
        title: shown(paper.title),
        authors: shown(paper.authors),
        year: shown(paper.year),
        journal: shown(paper.journal),
        status: paper.status || 'to_read',
        tags: (paper.tags || []).join(', '),
    });
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState('');

    const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

    const save = async (e) => {
        e.preventDefault();
        setSaving(true);
        setError('');
        try {
            const { paper: saved } = await updatePaper(workspaceId, paper.file_id, {
                ...form,
                tags: form.tags.split(',').map((tag) => tag.trim()).filter(Boolean),
            });
            onSaved(saved);
            onClose();
        } catch (err) {
            setError(errorMessage(err, 'Could not save the changes'));
        } finally {
            setSaving(false);
        }
    };

    return (
        <Dialog title="Edit paper details" onClose={onClose}>
            <form className="dialog-form" onSubmit={save}>
                <p className="dialog-hint">
                    Details read from a PDF are a best guess. Correct them here so search,
                    sorting and citations are right.
                </p>
                <label>Title<input name="title" value={form.title} onChange={change} required maxLength={300} /></label>
                <label>Authors <small>(separate with commas)</small>
                    <input name="authors" value={form.authors} onChange={change} maxLength={500} />
                </label>
                <div className="dialog-row">
                    <label>Year<input name="year" value={form.year} onChange={change} maxLength={10} /></label>
                    <label>Status
                        <select name="status" value={form.status} onChange={change}>
                            {Object.entries(STATUS_LABELS).map(([value, label]) => (
                                <option key={value} value={value}>{label}</option>
                            ))}
                        </select>
                    </label>
                </div>
                <label>Journal or source<input name="journal" value={form.journal} onChange={change} maxLength={300} /></label>
                <label>Tags <small>(separate with commas)</small>
                    <input name="tags" value={form.tags} onChange={change} placeholder="cosmology, thesis, to cite" />
                </label>
                {error && <div className="dialog-error">{error}</div>}
                <div className="dialog-actions">
                    <button type="button" className="secondary" onClick={onClose}>Cancel</button>
                    <button type="submit" disabled={saving}>{saving ? 'Saving...' : 'Save'}</button>
                </div>
            </form>
        </Dialog>
    );
}

function CopyBox({ label, text }) {
    const [copied, setCopied] = useState(false);

    const copy = async () => {
        await navigator.clipboard.writeText(text);
        setCopied(true);
        setTimeout(() => setCopied(false), 1500);
    };

    return (
        <div className="copy-box">
            <div className="copy-box-header">
                <span>{label}</span>
                <button onClick={copy}>{copied ? <><FiCheck /> Copied</> : <><FiCopy /> Copy</>}</button>
            </div>
            <pre>{text}</pre>
        </div>
    );
}

export function CiteDialog({ paper, onClose }) {
    return (
        <Dialog title="Cite this paper" onClose={onClose}>
            <CopyBox label="APA" text={toApa(paper)} />
            <CopyBox label="BibTeX" text={toBibtex(paper)} />
            <p className="dialog-hint">Check the details before you use them, especially for uploaded PDFs.</p>
        </Dialog>
    );
}

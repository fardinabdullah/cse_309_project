// Citations built from the details saved with each paper. Check them before
// submitting anything: details guessed from a PDF can be wrong.

const known = (value) => (value && value !== "Unknown" ? String(value).trim() : "");

const authorList = (paper) =>
    known(paper.authors)
        .split(",")
        .map((name) => name.trim())
        .filter((name) => name && name !== "et al.");

const hasEtAl = (paper) => known(paper.authors).includes("et al.");

const surname = (name) => {
    const parts = name.split(/\s+/);
    return parts[parts.length - 1];
};

const initials = (name) =>
    name
        .split(/\s+/)
        .slice(0, -1)
        .map((part) => `${part[0]}.`)
        .join(" ");

export const citationKey = (paper) => {
    const first = authorList(paper)[0];
    const word = known(paper.title).split(/\s+/).find((w) => w.length > 3) || "paper";
    return [first ? surname(first) : "anon", known(paper.year), word]
        .join("")
        .normalize("NFD")
        .replace(/[^A-Za-z0-9]/g, "")
        .toLowerCase();
};

export const toBibtex = (paper) => {
    const journal = known(paper.journal);
    // arXiv papers get "arXiv:id [category]" as their journal until they are published
    const published = journal && !journal.startsWith("arXiv");
    const title = known(paper.title);
    const fields = [
        // Double braces keep the title's capital letters
        ["title", title && `{${title}}`],
        ["author", [...authorList(paper), ...(hasEtAl(paper) ? ["others"] : [])].join(" and ")],
        ["year", known(paper.year)],
        ["journal", published ? journal : ""],
        ["doi", paper.doi],
        ["eprint", paper.arxiv_id],
        ["archivePrefix", paper.arxiv_id && "arXiv"],
    ].filter(([, value]) => value);
    const body = fields.map(([name, value]) => `  ${name} = {${value}}`).join(",\n");
    return `@${published ? "article" : "misc"}{${citationKey(paper)},\n${body}\n}`;
};

export const toApa = (paper) => {
    const authors = authorList(paper).map((name) =>
        initials(name) ? `${surname(name)}, ${initials(name)}` : name);
    const names = hasEtAl(paper) ? `${authors.join(", ")}, et al.`
        : authors.length > 1 ? `${authors.slice(0, -1).join(", ")}, & ${authors[authors.length - 1]}`
        : authors[0] || "";
    const year = known(paper.year) ? `(${known(paper.year)})` : "(n.d.)";
    const source = known(paper.journal) ? ` ${known(paper.journal)}.` : "";
    const link = paper.doi ? ` https://doi.org/${paper.doi}`
        : paper.arxiv_id ? ` https://arxiv.org/abs/${paper.arxiv_id}` : "";
    return `${names} ${year}. ${known(paper.title) || "Untitled"}.${source}${link}`.trim();
};

export const download = (filename, text) => {
    const url = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
    const link = Object.assign(document.createElement("a"), { href: url, download: filename });
    link.click();
    URL.revokeObjectURL(url);
};

export const STATUS_LABELS = { to_read: "To read", reading: "Reading", done: "Done" };

// Notes as Markdown, grouped by paper, for pasting into a write-up or notebook
export const notesToMarkdown = (papers) =>
    papers
        .filter((paper) => (paper.notes || []).length)
        .map((paper) => {
            const heading = `## ${known(paper.title) || paper.filename || "Untitled"}`;
            const source = [known(paper.authors), known(paper.year)].filter(Boolean).join(", ");
            const notes = paper.notes
                .map((note) => `- ${note.page ? `(p. ${note.page}) ` : ""}${note.text.replace(/\n+/g, " ")}`)
                .join("\n");
            return `${heading}\n${source ? `*${source}*\n` : ""}\n${notes}`;
        })
        .join("\n\n") + "\n";

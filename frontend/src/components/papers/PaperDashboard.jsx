import { useEffect, useState } from 'react';
import { getPaperDashboard, getTopics } from '../../api/paperApi';

function PaperDashboard({ workspaceId, paperCount, onTopicClick }) {
    const [stats, setStats] = useState(null);
    const [topics, setTopics] = useState(null);
    const [loading, setLoading] = useState(true);
    const [expandedCategory, setExpandedCategory] = useState(null);

    useEffect(() => {
        let cancelled = false;

        const load = async () => {
            try {
                const [dashboard, allTopics] = await Promise.all([
                    getPaperDashboard(workspaceId),
                    getTopics(workspaceId),
                ]);
                if (cancelled) return;
                setStats(dashboard);
                setTopics(allTopics);
            } catch (error) {
                console.error('Dashboard error:', error);
            } finally {
                if (!cancelled) setLoading(false);
            }
        };

        load();
        return () => { cancelled = true; };
    }, [workspaceId, paperCount]);

    const getTopicCount = (category) => {
        if (!topics) return 0;
        return Object.keys(topics[category] || {}).length;
    };

    const getTopicList = (category) => {
        if (!topics) return [];
        return Object.keys(topics[category] || {});
    };

    const getPapersForTopic = (category, topicName) => {
        if (!topics || !topics[category]) return [];
        const topicData = topics[category][topicName];
        return topicData?.papers || [];
    };

    const toggleCategory = (category) => {
        if (expandedCategory === category) {
            setExpandedCategory(null);
        } else {
            setExpandedCategory(category);
        }
    };

    // Handle paper click - Pass the paper ID up to parent
    const handlePaperClick = (paperId) => {
        if (onTopicClick) {
            onTopicClick(paperId);
        } else {
            alert('Opening paper: ' + paperId);
        }
    };

    if (loading) {
        return <div className="dashboard-loading">Loading statistics...</div>;
    }

    if (!stats || stats.total_papers === 0) {
        return (
            <div className="dashboard-empty">
                <p>No papers to analyze yet</p>
                <p>Upload papers to see statistics</p>
            </div>
        );
    }

    const hardCount = getTopicCount('hard');
    const moderateCount = getTopicCount('moderate');
    const easyCount = getTopicCount('easy');
    const totalTopics = hardCount + moderateCount + easyCount;

    const renderTopicList = (category) => {
        if (expandedCategory !== category) return null;

        return (
            <div className="topic-items">
                {getTopicList(category).map((topicName) => (
                    <div key={topicName} className="topic-item-group">
                        <div className="topic-item-name">{topicName}</div>
                        {getPapersForTopic(category, topicName).map((paper) => (
                            <div
                                key={paper.id}
                                className="topic-paper-link"
                                onClick={() => handlePaperClick(paper.id)}
                            >
                                <span className="paper-link-title">{paper.title}</span>
                                <span className="paper-link-action">Open</span>
                            </div>
                        ))}
                    </div>
                ))}
            </div>
        );
    };

    return (
        <div className="paper-dashboard">
            <h3>Paper Dashboard</h3>

            <div className="dashboard-two-col">
                {/* Left Column - Stats */}
                <div className="dashboard-left">
                    <div className="dashboard-stats">
                        <div className="stat-item">
                            <span className="stat-number">{stats.total_papers}</span>
                            <span className="stat-label">Total Papers</span>
                        </div>
                        <div className="stat-item">
                            <span className="stat-number">{Object.keys(stats.papers_by_year || {}).length}</span>
                            <span className="stat-label">Years Covered</span>
                        </div>
                        <div className="stat-item">
                            <span className="stat-number">{totalTopics}</span>
                            <span className="stat-label">Rated Topics</span>
                        </div>
                    </div>

                    <div className="dashboard-breakdown">
                        {stats.papers_by_year && Object.keys(stats.papers_by_year).length > 0 && (
                            <div>
                                <h4>Papers by Year</h4>
                                <div className="breakdown-tag-list">
                                    {Object.entries(stats.papers_by_year)
                                        .sort((a, b) => b[0].localeCompare(a[0]))
                                        .map(([year, count]) => (
                                            <span key={year} className="breakdown-tag">
                                                {year} <span className="tag-count">{count}</span>
                                            </span>
                                        ))}
                                </div>
                            </div>
                        )}

                        {stats.top_authors && stats.top_authors.length > 0 && (
                            <div>
                                <h4>First Authors</h4>
                                <div className="breakdown-tag-list">
                                    {stats.top_authors.map(([author, count]) => (
                                        <span key={author} className="breakdown-tag">
                                            {author} <span className="tag-count">{count} paper{count > 1 ? 's' : ''}</span>
                                        </span>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* Right Column - Topics */}
                <div className="dashboard-right">
                    <div className="topics-summary">
                        <h4>Topics by Difficulty</h4>
                        {totalTopics > 0 ? (
                            <>
                                <div className="topic-stat-item hard" onClick={() => toggleCategory('hard')}>
                                    <span className="topic-dot">🔴</span>
                                    <span className="topic-label">Hard</span>
                                    <span className="topic-count">{hardCount}</span>
                                </div>
                                {renderTopicList('hard')}
                                <div className="topic-stat-item moderate" onClick={() => toggleCategory('moderate')}>
                                    <span className="topic-dot">🟡</span>
                                    <span className="topic-label">Moderate</span>
                                    <span className="topic-count">{moderateCount}</span>
                                </div>
                                {renderTopicList('moderate')}
                                <div className="topic-stat-item easy" onClick={() => toggleCategory('easy')}>
                                    <span className="topic-dot">🟢</span>
                                    <span className="topic-label">Easy</span>
                                    <span className="topic-count">{easyCount}</span>
                                </div>
                                {renderTopicList('easy')}
                            </>
                        ) : (
                            <div className="topics-empty">
                                <p>No topics rated yet</p>
                                <p className="hint">Rate topics while reading papers</p>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
}

export default PaperDashboard;
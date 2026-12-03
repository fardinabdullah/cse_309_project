import { useState } from 'react';
import { FiThumbsUp, FiMeh, FiThumbsDown } from 'react-icons/fi';
import { rateTopic } from '../../api/paperApi';
import { errorMessage } from '../../api/client';

function TopicRating({ paperId, workspaceId }) {
    const [isLoading, setIsLoading] = useState(false);
    const [ratingMessage, setRatingMessage] = useState('');
    const [selected, setSelected] = useState(null);
    const [topicName, setTopicName] = useState('');

    const handleRate = async (category) => {
        if (!topicName.trim()) {
            setRatingMessage('Enter a topic name first');
            return;
        }

        setIsLoading(true);
        setSelected(category);

        try {
            const data = await rateTopic(workspaceId, paperId, topicName.trim(), category);
            setRatingMessage(data.message);
            setTopicName('');
        } catch (error) {
            setRatingMessage(errorMessage(error, 'Failed to rate topic'));
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="topic-rating">
            <h4>How hard is this topic for you?</h4>
            <p className="rating-subtitle">
                Rated topics appear on the workspace dashboard
            </p>

            <div className="topic-input">
                <input 
                    type="text" 
                    placeholder="Enter topic name (e.g., MCMC, Statistics)"
                    value={topicName}
                    onChange={(e) => setTopicName(e.target.value)}
                    className="topic-name-input"
                />
            </div>

            <div className="rating-buttons">
                <button 
                    className={`rating-btn hard ${selected === 'hard' ? 'selected' : ''}`}
                    onClick={() => handleRate('hard')}
                    disabled={isLoading}
                >
                    <FiThumbsDown /> Hard
                </button>
                <button 
                    className={`rating-btn moderate ${selected === 'moderate' ? 'selected' : ''}`}
                    onClick={() => handleRate('moderate')}
                    disabled={isLoading}
                >
                    <FiMeh /> Moderate
                </button>
                <button 
                    className={`rating-btn easy ${selected === 'easy' ? 'selected' : ''}`}
                    onClick={() => handleRate('easy')}
                    disabled={isLoading}
                >
                    <FiThumbsUp /> Easy
                </button>
            </div>

            {ratingMessage && (
                <div className="rating-message">
                    <span>{ratingMessage}</span>
                </div>
            )}
        </div>
    );
}

export default TopicRating;
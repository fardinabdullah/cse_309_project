import { useState } from "react";
import { 
    FiFolder, 
    FiAlertCircle,
    FiEye,
    FiEyeOff,
    FiArrowRight,
    FiSearch,
    FiBookOpen
} from "react-icons/fi";
import "../../styles/login.css";
import { signup } from "../../api/authApi";
import { errorMessage } from "../../api/client";

function Signup({ onSwitchToLogin }) {
    const [formData, setFormData] = useState({
        name: "",
        email: "",
        password: "",
        confirmPassword: ""
    });
    const [showPassword, setShowPassword] = useState(false);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const handleChange = (e) => {
        setFormData({
            ...formData,
            [e.target.name]: e.target.value
        });
    };

    const handleSignup = async (e) => {
        e.preventDefault();
        setError("");

        if (formData.password !== formData.confirmPassword) {
            setError("Passwords do not match");
            return;
        }

        if (formData.password.length < 8) {
            setError("Password must be at least 8 characters");
            return;
        }

        setLoading(true);

        try {
            await signup({
                name: formData.name,
                email: formData.email,
                password: formData.password
            });

            setLoading(false);
            
            if (onSwitchToLogin) {
                onSwitchToLogin();
            }

        } catch (error) {
            setError(errorMessage(error, "Signup failed. Please try again."));
            setLoading(false);
        }
    };

    return (
        <div className="login-page">
            <div className="grid-pattern"></div>

            <div className="login-brand">
                <div className="brand-badge">
                    <span className="dot"></span>
                    <span>Smart Workspace Manager</span>
                </div>

                <h1>Smart Workspace Manager</h1>
                <p className="tagline">
                    Keep your research papers and documents in one place.
                </p>

                <div className="features">
                    <div className="feature-item">
                        <span className="icon blue"><FiFolder size={18} /></span>
                        <span>
                            <strong>Workspaces</strong>: group papers and documents by project
                        </span>
                    </div>
                    <div className="feature-item">
                        <span className="icon purple"><FiSearch size={18} /></span>
                        <span>
                            <strong>Full-text search</strong>: search inside all your PDFs at once
                        </span>
                    </div>
                    <div className="feature-item">
                        <span className="icon green"><FiBookOpen size={18} /></span>
                        <span>
                            <strong>Reading progress</strong>: pick up where you left off
                        </span>
                    </div>
                </div>
            </div>

            <div className="login-card">
                <div className="card-header">
                    <div className="greeting">CREATE ACCOUNT</div>
                    <h2>Create your account</h2>
                    <p className="subtitle">Your workspaces are private to you</p>
                </div>

                {error && (
                    <div className="error-message">
                        <FiAlertCircle className="error-icon" />
                        {error}
                    </div>
                )}

                <form onSubmit={handleSignup}>
                    <div className="input-group">
                        <label>Full Name <span className="required">*</span></label>
                        <input
                            type="text"
                            name="name"
                            placeholder="Enter your full name"
                            value={formData.name}
                            onChange={handleChange}
                            required
                        />
                    </div>

                    <div className="input-group">
                        <label>Email Address <span className="required">*</span></label>
                        <input
                            type="email"
                            name="email"
                            placeholder="Enter your email"
                            value={formData.email}
                            onChange={handleChange}
                            required
                        />
                    </div>

                    <div className="input-group">
                        <label>Password <span className="required">*</span></label>
                        <div className="password-box">
                            <input
                                type={showPassword ? "text" : "password"}
                                name="password"
                                placeholder="Create a password (min 8 chars)"
                                value={formData.password}
                                onChange={handleChange}
                                required
                            />
                        </div>
                    </div>

                    <div className="input-group">
                        <label>Confirm Password <span className="required">*</span></label>
                        <div className="password-box">
                            <input
                                type={showPassword ? "text" : "password"}
                                name="confirmPassword"
                                placeholder="Confirm your password"
                                value={formData.confirmPassword}
                                onChange={handleChange}
                                required
                            />
                            <button
                                type="button"
                                onClick={() => setShowPassword(!showPassword)}
                                className="show-btn"
                            >
                                {showPassword ? <FiEyeOff size={18} /> : <FiEye size={18} />}
                            </button>
                        </div>
                    </div>

                    <button
                        className="login-button"
                        type="submit"
                        disabled={loading}
                    >
                        <span className="btn-content">
                            {loading ? (
                                <>
                                    <span className="spinner"></span>
                                    Creating account...
                                </>
                            ) : (
                                <>
                                    Create Account <FiArrowRight />
                                </>
                            )}
                        </span>
                    </button>
                </form>

                <p className="signup-link">
                    Already have an account?{" "}
                    <span 
                        className="signup-text"
                        onClick={() => {
                            if (onSwitchToLogin) {
                                onSwitchToLogin();
                            }
                        }}
                    >
                        Login here
                    </span>
                </p>
            </div>
        </div>
    );
}

export default Signup;
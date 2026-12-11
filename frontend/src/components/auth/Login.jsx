import { useState } from "react";
import { 
    FiEye, 
    FiEyeOff,
    FiAlertCircle,
    FiArrowRight
} from "react-icons/fi";
import "../../styles/login.css";
import BrandPanel from "./BrandPanel";
import { login } from "../../api/authApi";
import { errorMessage } from "../../api/client";

function Login({ onLogin, onSwitchToSignup }) {
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [showPassword, setShowPassword] = useState(false);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const handleLogin = async (e) => {
        e.preventDefault();
        setError("");
        setLoading(true);

        try {
            await login({ email, password });
            setLoading(false);

            if (onLogin) {
                onLogin();
            }
        } catch (error) {
            setError(errorMessage(error, "Login failed. Please try again."));
            setLoading(false);
        }
    };

    return (
        <div className="login-page">
            <div className="grid-pattern"></div>

            {/* LEFT - Branding Section */}
            <BrandPanel />

            {/* RIGHT - Login Card */}
            <div className="login-card">
                <div className="card-header">
                    <div className="greeting">WELCOME BACK</div>
                    <h2>Login to your account</h2>
                    <p className="subtitle">Continue managing your workspaces</p>
                </div>

                {error && (
                    <div className="error-message">
                        <FiAlertCircle className="error-icon" />
                        {error}
                    </div>
                )}

                <form onSubmit={handleLogin}>
                    <div className="input-group">
                        <label>
                            Email Address <span className="required">*</span>
                        </label>
                        <input
                            type="email"
                            placeholder="Enter your email"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            required
                        />
                    </div>

                    <div className="input-group">
                        <label>
                            Password <span className="required">*</span>
                        </label>
                        <div className="password-box">
                            <input
                                type={showPassword ? "text" : "password"}
                                placeholder="Enter your password"
                                value={password}
                                onChange={(e) => setPassword(e.target.value)}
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
                                    Logging in...
                                </>
                            ) : (
                                <>
                                    Login <FiArrowRight />
                                </>
                            )}
                        </span>
                    </button>
                </form>

                <p className="signup-link">
                    Don't have an account?{" "}
                    <span 
                        className="signup-text"
                        onClick={() => {
                            if (onSwitchToSignup) {
                                onSwitchToSignup();
                            }
                        }}
                    >
                        Sign up now
                    </span>
                </p>
            </div>
        </div>
    );
}

export default Login;
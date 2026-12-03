import axios from "axios";

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL });

api.interceptors.request.use((config) => {
    const token = localStorage.getItem("token");
    if (token) {
        config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
});

// An expired session sends the user back to the login screen
api.interceptors.response.use(
    (response) => response,
    (error) => {
        if (error.response?.status === 401 && localStorage.getItem("token")) {
            localStorage.removeItem("token");
            window.dispatchEvent(new Event("session-expired"));
        }
        return Promise.reject(error);
    }
);

export const errorMessage = (error, fallback) => {
    if (!error.response) {
        return "Can't reach the server. It may be starting up, so try again in a minute.";
    }
    const detail = error.response.data?.detail;
    if (Array.isArray(detail)) {
        return detail.map((item) => item.msg).join(". ");
    }
    return detail || fallback;
};

export default api;

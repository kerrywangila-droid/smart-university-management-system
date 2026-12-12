import axios from "axios";

const API = axios.create({
    baseURL: "http://localhost:8000",
    withCredentials: true,
});

API.interceptors.request.use((config) => {
    if (["post", "put", "patch", "delete"].includes(config.method?.toLowerCase())) {
        const csrfCookie = document.cookie
            .split("; ")
            .find((row) => row.startsWith("csrftoken="));
        if (csrfCookie) {
            config.headers["X-CSRFToken"] = decodeURIComponent(csrfCookie.split("=")[1]);
        }
    }
    return config;
});

export default API;
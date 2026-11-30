import axios from "axios";

export const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const fetchArticles = (params = {}) => axios.get(`${API}/articles`, { params }).then((r) => r.data);
export const fetchArticle = (slug) => axios.get(`${API}/articles/${slug}`).then((r) => r.data);
export const subscribe = (email) => axios.post(`${API}/subscribe`, { email });

export const authed = async (getToken) => ({ headers: { Authorization: `Bearer ${await getToken()}` } });

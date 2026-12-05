import axios from 'axios';

/**
 * API client.
 *
 * Local development: Vite proxies /api -> http://127.0.0.1:8000.
 * Deployed frontend: set VITE_API_BASE_URL to the FastAPI origin plus /api,
 * for example https://bds-api.onrender.com/api.
 */
const baseURL = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');

const client = axios.create({
  baseURL,
  timeout: 30000,
});

function friendlyError(error) {
  if (error.code === 'ECONNABORTED') return 'The API request timed out.';
  if (!error.response) return 'The API is unreachable. Check that the backend is running.';
  return `The API returned ${error.response.status}.`;
}

client.interceptors.response.use(
  (response) => response,
  (error) => Promise.reject(new Error(friendlyError(error))),
);

export async function getHealth() {
  const { data } = await client.get('/health');
  return data;
}

export async function getOverview() {
  const { data } = await client.get('/overview');
  return data;
}

export async function getActivity(name) {
  const { data } = await client.get(`/${name}`);
  return data;
}

export async function getChart(name, chart) {
  const { data } = await client.get(`/${name}/chart/${chart}`);
  return data;
}

export async function getHiveQueries() {
  const { data } = await client.get('/hive/queries');
  return data;
}

export async function getKafkaWindows() {
  const { data } = await client.get('/kafka/windows');
  return data;
}

export async function getFlinkAlerts() {
  const { data } = await client.get('/flink/alerts');
  return data;
}

export async function getMongoAggregations() {
  const { data } = await client.get('/mongo/aggregations');
  return data;
}

export async function getProductCatalogue() {
  const { data } = await client.get('/mongo/catalogue');
  return data;
}

export async function getCatalogueChart(chart) {
  const { data } = await client.get(`/mongo/catalogue/chart/${chart}`);
  return data;
}

export async function getAnalyticsHourly() {
  const { data } = await client.get('/analytics/hourly');
  return data;
}

export default client;

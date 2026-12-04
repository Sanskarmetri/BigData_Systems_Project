import axios from 'axios';

/**
 * API client. In dev mode Vite proxies /api -> http://127.0.0.1:8000
 * (see vite.config.js), so a single baseURL works everywhere.
 */
const client = axios.create({
  baseURL: '/api',
  timeout: 30000,
});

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

import { useEffect, useState } from 'react';
import { getActivity, getProductCatalogue, getCatalogueChart } from '../api/client.js';
import StatCard from '../components/StatCard.jsx';
import ModeBanner from '../components/ModeBanner.jsx';
import DataTable from '../components/DataTable.jsx';
import SectionCard from '../components/SectionCard.jsx';
import PageHeader from '../components/PageHeader.jsx';
import NotRun from '../components/NotRun.jsx';
import { Loading, ErrorBox } from '../components/Loader.jsx';
import { LabelValueBar, LabelValuePie } from '../charts/GenericCharts.jsx';

const labelRows = (rows, pick) => (rows || []).map((r) => ({
  label: String(r._id ?? r.label ?? ''),
  value: Number(pick(r) ?? 0),
}));

export default function MongoRecords() {
  const [catalogue, setCatalogue] = useState(null);
  const [legacy, setLegacy] = useState(null);
  const [charts, setCharts] = useState({ category: [], brand: [], warehouse: [], price_bands: [] });
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.all([
      getProductCatalogue(),
      getActivity('mongo'),
      getCatalogueChart('category'),
      getCatalogueChart('brand'),
      getCatalogueChart('warehouse'),
      getCatalogueChart('price_bands'),
    ])
      .then(([cat, old, category, brand, warehouse, price_bands]) => {
        setCatalogue(cat);
        setLegacy(old);
        setCharts({ category, brand, warehouse, price_bands });
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <ErrorBox message={error} />;
  if (!catalogue) return <Loading what="MongoDB catalogue results" />;
  if (catalogue.status === 'not_run') {
    return (
      <NotRun
        eyebrow="Activity 04 · Document database"
        title="MongoDB product catalogue"
        subtitle="Schema validation, CRUD, indexes and aggregation pipelines."
        message={catalogue.message}
        command="docker compose up -d mongo && ./run_activity.sh 4"
      />
    );
  }

  const ops = catalogue.operations || {};
  const create = ops.create || {};
  const read = ops.read || {};
  const update = ops.update || {};
  const del = ops.delete || {};
  const idx = ops.indexes || {};
  const aggs = catalogue.aggregations || {};
  const samples = read.filtered_electronics || [];

  return (
    <div>
      <PageHeader
        eyebrow="Activity 04 · Document database"
        title="MongoDB product catalogue"
        subtitle={<>Product documents in <span className="mono">{catalogue.database}.{catalogue.collection}</span>: schema-validated CRUD, unique/compound indexes and four aggregation pipelines ($group, $bucket). A live MongoDB server is used when available; otherwise the mongomock emulator is explicitly labelled SIMULATED.</>}
      />

      <ModeBanner mode={catalogue.mode} detail={catalogue.mode_detail} />

      <div className="grid cols-4">
        <StatCard label="Products inserted" value={(create.inserted ?? 0).toLocaleString()} sub={`${create.validation_rejected ?? 0} invalid rejected`} tone="accent" />
        <StatCard label="Updated" value={(update.update_many_modified ?? 0) + (update.update_one_modified ?? 0)} sub={update.upserted_id ? '1 upsert included' : 'no upsert'} tone="good" />
        <StatCard label="Deleted" value={(del.delete_one ?? 0) + (del.delete_many ?? 0)} sub="filtered deletes" />
        <StatCard label="Aggregations" value={Object.keys(aggs).length} sub={`${(idx.created || []).length} indexes`} tone="warn" />
      </div>

      <div className="card">
        <h3>Engine &amp; indexes</h3>
        <p className="muted small" style={{ margin: 0, lineHeight: 1.7 }}>
          <span className="badge info">{catalogue.engine}</span><br />
          Indexes: {(idx.created || []).map((n) => (
            <span key={n} className="mono" style={{ marginRight: 8 }}>{n}</span>
          ))}
        </p>
      </div>

      <div className="grid cols-2">
        <SectionCard title="Average price by category ($group)">
          <LabelValueBar data={labelRows(charts.category, (r) => r.avg_price)} valueName="Avg price (₹)" />
        </SectionCard>
        <SectionCard title="Stock by brand ($group)">
          <LabelValueBar data={labelRows(charts.brand, (r) => r.stock)} valueName="Units in stock" />
        </SectionCard>
        <SectionCard title="Products per warehouse ($group)">
          <LabelValueBar data={labelRows(charts.warehouse, (r) => r.products)} valueName="Products" />
        </SectionCard>
        <SectionCard title="Products by price band ($bucket)">
          <LabelValuePie data={labelRows(charts.price_bands, (r) => r.products).map((r, i) => ({ ...r, label: `${r.label}–${[1000, 5000, 10000, 25000, 1000000][i] || '+'}` }))} valueName="Products" />
        </SectionCard>
      </div>

      <SectionCard title="Aggregation pipelines executed">
        {Object.entries(aggs).map(([name, body]) => (
          <div className="query-item" key={name}>
            <div className="query-head" style={{ cursor: 'default' }}>
              <span className="query-title">{name}</span>
              <span className="badge info">{body.rows.length} rows</span>
            </div>
            <div className="query-body">
              <pre className="code">{JSON.stringify(body.pipeline, null, 2)}</pre>
              <div style={{ marginTop: 10 }}>
                <DataTable
                  columns={Object.keys(body.rows[0] || {}).map((k) => ({ key: k, label: k }))}
                  rows={body.rows}
                  keyPrefix={name}
                />
              </div>
            </div>
          </div>
        ))}
      </SectionCard>

      <SectionCard title={`Sample product documents (${samples.length})`}>
        <DataTable
          columns={[
            { key: 'sku', label: 'SKU', mono: true },
            { key: 'name', label: 'Product' },
            { key: 'category', label: 'Category' },
            { key: 'brand', label: 'Brand' },
            { key: 'price', label: 'Price', numeric: true, format: (v) => `₹${Number(v).toLocaleString(undefined, { maximumFractionDigits: 0 })}` },
            { key: 'stock', label: 'Stock', numeric: true },
            { key: 'rating', label: 'Rating', numeric: true },
            { key: 'warehouse', label: 'Warehouse' },
          ]}
          rows={samples}
          keyPrefix="product"
        />
      </SectionCard>

      {legacy && legacy.status !== 'not_run' && (
        <SectionCard title="Additional CRUD demonstration — patient records (legacy)">
          <p className="muted small">
            The original hospital-records workload remains available as an extra MongoDB
            demonstration: {legacy.headline}. It is not the submitted Activity 4 dataset;
            the E-Commerce Product Catalogue above is.
          </p>
        </SectionCard>
      )}
    </div>
  );
}

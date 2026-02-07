import React, { useState } from 'react';
import axios from 'axios';
import { RefreshCw, Plus, Trash2, Edit2, Search } from 'lucide-react';

const API_BASE = 'http://localhost:8000/api';

export default function DebugPanel() {
  const [activeTab, setActiveTab] = useState('nodes');
  const [logs, setLogs] = useState([]);

  const addLog = (msg, type = 'info') => {
    setLogs(prev => [{ msg, type, time: new Date().toLocaleTimeString() }, ...prev]);
  };

  return (
    <div className="p-6 max-w-6xl mx-auto bg-gray-50 min-h-screen">
      <h1 className="text-3xl font-bold mb-6 text-gray-800">System Debug Panel</h1>
      
      <div className="flex gap-4 mb-6 border-b border-gray-200 pb-2">
        {['nodes', 'edges', 'search'].map(tab => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`px-4 py-2 rounded-lg font-medium transition-colors ${
              activeTab === tab 
                ? 'bg-blue-600 text-white' 
                : 'bg-white text-gray-600 hover:bg-gray-100'
            }`}
          >
            {tab.charAt(0).toUpperCase() + tab.slice(1)} Manager
          </button>
        ))}
      </div>

      <div className="grid grid-cols-3 gap-6">
        <div className="col-span-2">
          {activeTab === 'nodes' && <NodeManager addLog={addLog} />}
          {activeTab === 'edges' && <EdgeManager addLog={addLog} />}
          {activeTab === 'search' && <SearchTester addLog={addLog} />}
        </div>
        
        <div className="col-span-1 bg-white p-4 rounded-xl shadow-sm h-[600px] overflow-hidden flex flex-col">
          <div className="flex justify-between items-center mb-4">
            <h3 className="font-bold text-gray-700">Operation Logs</h3>
            <button onClick={() => setLogs([])} className="text-xs text-gray-400 hover:text-gray-600">Clear</button>
          </div>
          <div className="flex-1 overflow-y-auto space-y-2 font-mono text-sm">
            {logs.map((log, i) => (
              <div key={i} className={`p-2 rounded ${
                log.type === 'error' ? 'bg-red-50 text-red-700' : 
                log.type === 'success' ? 'bg-green-50 text-green-700' : 'bg-gray-50 text-gray-600'
              }`}>
                <span className="text-xs opacity-50 block">{log.time}</span>
                {log.msg}
              </div>
            ))}
            {logs.length === 0 && <div className="text-center text-gray-400 mt-10">No logs yet</div>}
          </div>
        </div>
      </div>
    </div>
  );
}

function NodeManager({ addLog }) {
  const [nodeId, setNodeId] = useState('');
  const [text, setText] = useState('');
  const [metadata, setMetadata] = useState('{}');
  const [result, setResult] = useState(null);

  const createNode = async () => {
    try {
      const res = await axios.post(`${API_BASE}/nodes`, {
        text,
        metadata: JSON.parse(metadata)
      });
      addLog(`Created Node: ${res.data.id}`, 'success');
      setNodeId(res.data.id);
      setResult(res.data);
    } catch (err) {
      addLog(`Create Failed: ${err.message}`, 'error');
    }
  };

  const getNode = async () => {
    if (!nodeId) return;
    try {
      const res = await axios.get(`${API_BASE}/nodes/${nodeId}`);
      addLog(`Fetched Node: ${nodeId}`, 'success');
      setResult(res.data);
    } catch (err) {
      addLog(`Fetch Failed: ${err.message}`, 'error');
    }
  };

  const updateNode = async () => {
    if (!nodeId) return;
    try {
      const res = await axios.put(`${API_BASE}/nodes/${nodeId}`, {
        text,
        metadata: JSON.parse(metadata)
      });
      addLog(`Updated Node: ${nodeId}`, 'success');
      setResult(res.data);
    } catch (err) {
      addLog(`Update Failed: ${err.message}`, 'error');
    }
  };

  const deleteNode = async () => {
    if (!nodeId) return;
    try {
      await axios.delete(`${API_BASE}/nodes/${nodeId}`);
      addLog(`Deleted Node: ${nodeId}`, 'success');
      setResult(null);
      setNodeId('');
    } catch (err) {
      addLog(`Delete Failed: ${err.message}`, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white p-6 rounded-xl shadow-sm space-y-4">
        <h3 className="font-bold text-lg text-gray-700 flex items-center gap-2">
          <Plus size={20} /> Create / Update Node
        </h3>
        <div className="space-y-3">
          <input
            type="text"
            placeholder="Node Text Content"
            className="w-full p-2 border rounded-lg"
            value={text}
            onChange={e => setText(e.target.value)}
          />
          <textarea
            placeholder='Metadata JSON (e.g. {"category": "test"})'
            className="w-full p-2 border rounded-lg font-mono text-sm h-24"
            value={metadata}
            onChange={e => setMetadata(e.target.value)}
          />
          <div className="flex gap-2">
            <button onClick={createNode} className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700">Create New</button>
            <button onClick={updateNode} className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700" disabled={!nodeId}>Update Current</button>
          </div>
        </div>
      </div>

      <div className="bg-white p-6 rounded-xl shadow-sm space-y-4">
        <h3 className="font-bold text-lg text-gray-700 flex items-center gap-2">
          <Search size={20} /> Manage Existing Node
        </h3>
        <div className="flex gap-2">
          <input
            type="text"
            placeholder="Node ID"
            className="flex-1 p-2 border rounded-lg font-mono"
            value={nodeId}
            onChange={e => setNodeId(e.target.value)}
          />
          <button onClick={getNode} className="bg-gray-600 text-white px-4 py-2 rounded-lg hover:bg-gray-700">Fetch</button>
          <button onClick={deleteNode} className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700">Delete</button>
        </div>
      </div>

      {result && (
        <div className="bg-white p-6 rounded-xl shadow-sm">
          <h3 className="font-bold text-sm text-gray-500 mb-2 uppercase">Result View</h3>
          <pre className="bg-gray-900 text-green-400 p-4 rounded-lg overflow-x-auto text-xs">
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

function EdgeManager({ addLog }) {
  const [source, setSource] = useState('');
  const [target, setTarget] = useState('');
  const [type, setType] = useState('RELATED');
  const [weight, setWeight] = useState(1.0);
  const [result, setResult] = useState(null);

  const createEdge = async () => {
    try {
      const res = await axios.post(`${API_BASE}/edges`, {
        source,
        target,
        type,
        weight: parseFloat(weight),
        metadata: {}
      });
      addLog(`Created Edge: ${source} -> ${target}`, 'success');
      setResult(res.data);
    } catch (err) {
      addLog(`Create Edge Failed: ${err.message}`, 'error');
    }
  };

  const getEdge = async () => {
    try {
      const res = await axios.get(`${API_BASE}/edges/${source}/${target}`);
      addLog(`Fetched Edges: ${source} -> ${target}`, 'success');
      setResult(res.data);
    } catch (err) {
      addLog(`Fetch Edge Failed: ${err.message}`, 'error');
    }
  };

  return (
    <div className="space-y-6">
      <div className="bg-white p-6 rounded-xl shadow-sm space-y-4">
        <h3 className="font-bold text-lg text-gray-700">Edge Operations</h3>
        <div className="grid grid-cols-2 gap-4">
          <input
            type="text"
            placeholder="Source Node ID"
            className="p-2 border rounded-lg font-mono text-sm"
            value={source}
            onChange={e => setSource(e.target.value)}
          />
          <input
            type="text"
            placeholder="Target Node ID"
            className="p-2 border rounded-lg font-mono text-sm"
            value={target}
            onChange={e => setTarget(e.target.value)}
          />
          <input
            type="text"
            placeholder="Type (e.g. RELATED)"
            className="p-2 border rounded-lg"
            value={type}
            onChange={e => setType(e.target.value)}
          />
          <input
            type="number"
            placeholder="Weight (0.0 - 1.0)"
            className="p-2 border rounded-lg"
            value={weight}
            step="0.1"
            onChange={e => setWeight(e.target.value)}
          />
        </div>
        <div className="flex gap-2">
          <button onClick={createEdge} className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700">Create Edge</button>
          <button onClick={getEdge} className="bg-gray-600 text-white px-4 py-2 rounded-lg hover:bg-gray-700">Fetch Edges</button>
        </div>
      </div>

      {result && (
        <div className="bg-white p-6 rounded-xl shadow-sm">
          <pre className="bg-gray-900 text-green-400 p-4 rounded-lg overflow-x-auto text-xs">
            {JSON.stringify(result, null, 2)}
          </pre>
        </div>
      )}
    </div>
  );
}

function SearchTester({ addLog }) {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null);

  const runVectorSearch = async () => {
    try {
      const res = await axios.post(`${API_BASE}/search/vector`, {
        query_text: query,
        top_k: 5
      });
      addLog(`Vector Search: "${query}"`, 'success');
      setResults(res.data);
    } catch (err) {
      addLog(`Search Failed: ${err.message}`, 'error');
    }
  };

  return (
    <div className="bg-white p-6 rounded-xl shadow-sm space-y-4">
      <h3 className="font-bold text-lg text-gray-700">Search Tester</h3>
      <div className="flex gap-2">
        <input
          type="text"
          placeholder="Search query..."
          className="flex-1 p-2 border rounded-lg"
          value={query}
          onChange={e => setQuery(e.target.value)}
        />
        <button onClick={runVectorSearch} className="bg-purple-600 text-white px-4 py-2 rounded-lg hover:bg-purple-700">Vector Search</button>
      </div>
      
      {results && (
        <div className="mt-4 space-y-2">
          {results.map(r => (
            <div key={r.id} className="p-3 border rounded-lg hover:bg-gray-50">
              <div className="flex justify-between text-sm font-bold text-gray-700">
                <span>{r.id.slice(0, 8)}...</span>
                <span className="text-blue-600">{r.score.toFixed(4)}</span>
              </div>
              <p className="text-sm text-gray-600 mt-1">{r.text}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

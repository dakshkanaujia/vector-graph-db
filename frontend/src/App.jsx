import React, { useState } from 'react';
import { Search, Share2, Database, Layers, Settings, ChevronRight, Trash2 } from 'lucide-react';
import GraphVisualization from './components/GraphVisualization';
import IngestionModal from './components/Ingest/IngestionModal';
import DebugPanel from './components/DebugPanel';
import { api } from './services/api';

function App() {
  const [query, setQuery] = useState('');
  const [alpha, setAlpha] = useState(0.7);
  const [beta, setBeta] = useState(0.3);
  const [results, setResults] = useState([]);
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] });
  const [selectedNode, setSelectedNode] = useState(null);
  const [activeTab, setActiveTab] = useState('hybrid'); // vector, graph, hybrid
  const [loading, setLoading] = useState(false);

  const handleSearch = async () => {
    setLoading(true);
    try {
      let res;
      if (activeTab === 'vector') {
        res = await api.vectorSearch(query);
        setResults(res);
      } else if (activeTab === 'hybrid') {
        res = await api.hybridSearch(query, alpha, beta);
        setResults(res);
      }
      // For graph search, we usually need a start node, handled separately
      
      // Update graph with search results
      if (res && res.length > 0) {
        const newNodes = res.map((r, idx) => ({
          id: r.id,
          label: r.metadata?.text?.substring(0, 20) + '...' || r.text?.substring(0, 20) + '...',
          full_text: r.metadata?.text || r.text,
          color: idx === 0 ? '#ef4444' : '#10b981' // Top result red, others green
        }));
        setGraphData({ nodes: newNodes, edges: [] });
      } else {
        setGraphData({ nodes: [], edges: [] });
      }
    } catch (error) {
      console.error("Search failed", error);
    } finally {
      setLoading(false);
    }
  };

  const handleNodeClick = async (nodeId) => {
    try {
      // Fetch node details or expand graph
      const data = await api.graphSearch(nodeId, 2);
      setGraphData(prev => ({
        nodes: [...prev.nodes, ...data.nodes.filter(n => !prev.nodes.find(pn => pn.id === n.id))],
        edges: [...prev.edges, ...data.edges.filter(e => !prev.edges.find(pe => pe.from === e.from && pe.to === e.to))]
      }));
      
      const node = graphData.nodes.find(n => n.id === nodeId) || data.nodes.find(n => n.id === nodeId);
      setSelectedNode(node);
    } catch (error) {
      console.error("Graph expansion failed", error);
    }
  };
  
  const [isDebugOpen, setIsDebugOpen] = useState(false);
  const [isIngestOpen, setIsIngestOpen] = useState(false);

  const handleIngest = async (text) => {
    setLoading(true);
    try {
      const res = await api.ingest(text);
      alert(`Ingestion complete! Created ${res.nodes_created} nodes and ${res.entities_created} entities.`);
      setIsIngestOpen(false);
    } catch (error) {
      alert("Ingestion failed: " + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (e, id) => {
    e.stopPropagation(); // Prevent node click
    if (!confirm("Are you sure you want to delete this document?")) return;
    
    try {
      await api.deleteDocument(id);
      setResults(prev => prev.filter(r => r.id !== id));
      // Also remove from graph if present
      setGraphData(prev => ({
        nodes: prev.nodes.filter(n => n.id !== id),
        edges: prev.edges.filter(e => e.from !== id && e.to !== id)
      }));
      if (selectedNode?.id === id) setSelectedNode(null);
    } catch (error) {
      alert("Delete failed: " + (error.response?.data?.detail || error.message));
    }
  };

  const handleReset = async () => {
    if (!confirm("Are you sure you want to delete ALL data? This action cannot be undone.")) return;
    setLoading(true);
    try {
      await api.reset();
      setResults([]);
      setGraphData({ nodes: [], edges: [] });
      setSelectedNode(null);
      setQuery('');
      alert("All data has been deleted.");
    } catch (error) {
      alert("Reset failed: " + (error.response?.data?.detail || error.message));
    } finally {
      setLoading(false);
    }
  };



  return (
    <div className="min-h-screen bg-slate-950 text-slate-200 font-sans selection:bg-blue-500/30">
      {/* Header */}
      <header className="h-16 border-b border-slate-800 bg-slate-900/50 backdrop-blur-md flex items-center justify-between px-6 sticky top-0 z-40">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-violet-600 rounded-lg flex items-center justify-center shadow-lg shadow-blue-500/20">
            <Layers className="w-5 h-5 text-white" />
          </div>
          <h1 className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-violet-400">
            Hybrid Retrieval System
          </h1>
        </div>
        <div className="flex items-center gap-3">
          <button onClick={handleReset} className="px-4 py-2 rounded-lg text-red-400 hover:bg-red-500/10 hover:text-red-300 transition-colors flex items-center gap-2 border border-transparent hover:border-red-500/20">
            <Trash2 className="w-4 h-4" /> Reset Data
          </button>
          <button onClick={() => setIsIngestOpen(true)} className="btn-primary flex items-center gap-2">
            <Database className="w-4 h-4" /> Ingest Data
          </button>
          <button onClick={() => setIsDebugOpen(!isDebugOpen)} className="p-2 rounded-lg text-gray-400 hover:text-white hover:bg-slate-800" title="Toggle Debug Panel">
            <Settings className="w-5 h-5" />
          </button>
        </div>
      </header>

      {isDebugOpen ? (
        <div className="flex-1 overflow-auto bg-gray-100 text-gray-900">
          <DebugPanel />
        </div>
      ) : (
        <>
      <IngestionModal 
        isOpen={isIngestOpen} 
        onClose={() => setIsIngestOpen(false)} 
        onIngest={handleIngest} 
        loading={loading} 
      />

      <div className="flex gap-6 flex-1 h-[calc(100vh-140px)]">
        {/* Sidebar Controls */}
        <aside className="w-80 glass-panel p-6 flex flex-col gap-6 overflow-y-auto">
          <div className="space-y-4">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <Search className="w-5 h-5 text-blue-400" /> Search
            </h2>
            <div className="flex gap-2 p-1 bg-slate-800 rounded-lg">
              {['vector', 'hybrid'].map(tab => (
                <button
                  key={tab}
                  onClick={() => setActiveTab(tab)}
                  className={`flex-1 py-2 rounded-md text-sm font-medium transition-all ${
                    activeTab === tab ? 'bg-blue-600 text-white' : 'text-slate-400 hover:text-white'
                  }`}
                >
                  {tab.charAt(0).toUpperCase() + tab.slice(1)}
                </button>
              ))}
            </div>
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Enter query..."
              className="input-field"
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
            />
            
            {activeTab === 'hybrid' && (
              <div className="space-y-4 pt-4 border-t border-slate-700">
                <div className="flex justify-between text-sm">
                  <span className="text-slate-400">Vector Weight (α)</span>
                  <span>{alpha}</span>
                </div>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.1"
                  value={alpha}
                  onChange={(e) => {
                    setAlpha(parseFloat(e.target.value));
                    setBeta(1 - parseFloat(e.target.value));
                  }}
                  className="w-full accent-blue-500"
                />
                <div className="flex justify-between text-sm">
                  <span className="text-slate-400">Graph Weight (β)</span>
                  <span>{beta.toFixed(1)}</span>
                </div>
              </div>
            )}
            
            <button onClick={handleSearch} disabled={loading} className="btn-primary w-full">
              {loading ? 'Searching...' : 'Search'}
            </button>
          </div>

          <div className="space-y-4 flex-1">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <Layers className="w-5 h-5 text-purple-400" /> Results
            </h2>
            <div className="space-y-3">
              {results.map((res, idx) => (
                <div 
                  key={idx} 
                  className="p-3 bg-slate-800/50 rounded-lg border border-slate-700 hover:border-blue-500 cursor-pointer transition-all"
                  onClick={() => handleNodeClick(res.id)}
                >
                  <div className="flex justify-between items-start mb-1">
                    <span className="text-xs font-mono text-blue-400">ID: {res.id.substring(0,6)}</span>
                    <span className="text-xs bg-slate-700 px-2 py-0.5 rounded text-slate-300">
                      {res.final_score ? res.final_score.toFixed(3) : res.score?.toFixed(3)}
                    </span>
                    <button 
                      onClick={(e) => handleDelete(e, res.id)}
                      className="p-1.5 bg-red-500/10 rounded text-red-400 hover:bg-red-500/20 transition-colors ml-2"
                      title="Delete Document"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                  <p className="text-sm text-slate-300 line-clamp-2">{res.text || res.metadata?.text}</p>
                </div>
              ))}
            </div>
          </div>
        </aside>

        {/* Main Graph View */}
        <main className="flex-1 glass-panel p-6 relative flex flex-col">
          <GraphVisualization 
            nodes={graphData.nodes} 
            edges={graphData.edges} 
            onNodeClick={handleNodeClick} 
          />
          
          {selectedNode && (
            <div className="absolute bottom-6 right-6 w-80 glass-panel p-4 animate-in slide-in-from-bottom-10">
              <div className="flex justify-between items-start mb-2">
                <h3 className="font-semibold text-lg">Node Details</h3>
                <div className="flex gap-2">
                  <button 
                    onClick={(e) => handleDelete(e, selectedNode.id)}
                    className="p-1.5 bg-red-500/10 rounded text-red-400 hover:bg-red-500/20 transition-colors"
                    title="Delete Document"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                  <button onClick={() => setSelectedNode(null)} className="text-slate-400 hover:text-white">&times;</button>
                </div>
              </div>
              <div className="space-y-2 text-sm">
                <p><span className="text-slate-400">ID:</span> {selectedNode.id}</p>
                <p className="max-h-32 overflow-y-auto"><span className="text-slate-400">Text:</span> {selectedNode.full_text || selectedNode.text}</p>
              </div>
            </div>
          )}
        </main>
      </div>
      </>
      )}
    </div>
  );
}

export default App;

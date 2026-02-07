import React, { useEffect, useRef } from 'react';
import { Network } from 'vis-network';
import { DataSet } from 'vis-data';

const GraphVisualization = ({ nodes, edges, onNodeClick }) => {
  const containerRef = useRef(null);
  const networkRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const data = {
      nodes: new DataSet(nodes.map(n => ({
        id: n.id,
        label: n.entity_label ? `${n.entity_label}: ${n.label}` : (n.label || n.text?.substring(0, 15) + '...'),
        title: n.full_text || n.text,
        color: n.type === 'Entity' ? '#f59e0b' : (n.color || '#3b82f6'), // Orange for Entities, Blue for Concepts
        shape: n.type === 'Entity' ? 'box' : 'dot',
        font: { color: '#f8fafc' }
      }))),
      edges: new DataSet(edges.map(e => ({
        from: e.from || e.source,
        to: e.to || e.target,
        width: (e.weight || 0.5) * 5,
        color: { color: '#94a3b8', opacity: 0.5 }
      })))
    };

    const options = {
      nodes: {
        shape: 'dot',
        size: 20,
        borderWidth: 2,
        shadow: true,
      },
      edges: {
        smooth: {
          type: 'continuous'
        }
      },
      physics: {
        stabilization: false,
        barnesHut: {
          gravitationalConstant: -8000,
          springConstant: 0.04,
          springLength: 95
        }
      },
      interaction: {
        hover: true,
        tooltipDelay: 200
      }
    };

    networkRef.current = new Network(containerRef.current, data, options);

    networkRef.current.on("click", (params) => {
      if (params.nodes.length > 0) {
        const nodeId = params.nodes[0];
        onNodeClick(nodeId);
      }
    });

    return () => {
      if (networkRef.current) {
        networkRef.current.destroy();
      }
    };
  }, [nodes, edges, onNodeClick]);

  return (
    <div ref={containerRef} className="w-full h-full min-h-[500px] bg-slate-900 rounded-xl border border-slate-700 shadow-inner" />
  );
};

export default GraphVisualization;

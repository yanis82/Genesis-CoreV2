'use client';

import { useMemo, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import { Arrow, Environment, Grid, OrbitControls } from '@react-three/drei';
import * as THREE from 'three';

import { Design } from '@/lib/api';

function DroneModel({ design }: { design: Design }) {
  const propellers = useRef<THREE.Mesh[]>([]);

  useFrame((_, delta) => {
    for (const prop of propellers.current) {
      prop.rotation.y += delta * 25;
    }
  });

  propellers.current = [];

  const rotorCount = Number(design.parameters.num_rotors || 4);
  const propDiameterInch = Number(design.parameters.prop_diameter_inch || 10);
  const radius = useMemo(() => 0.25 + (propDiameterInch * 0.0254) / 2, [propDiameterInch]);
  const propRadius = (propDiameterInch * 0.0254) / 2;
  const armLength = radius * 1.3;

  return (
    <group>
      <mesh position={[0, 0, 0]}>
        <boxGeometry args={[0.28, 0.06, 0.28]} />
        <meshStandardMaterial color="#171717" metalness={0.85} roughness={0.3} />
      </mesh>

      {Array.from({ length: rotorCount }).map((_, index) => {
        const theta = (index / rotorCount) * Math.PI * 2;
        const x = Math.cos(theta) * radius;
        const z = Math.sin(theta) * radius;

        return (
          <group key={index} position={[x, 0, z]}>
            <mesh position={[-x / 2, 0, -z / 2]} rotation={[0, theta, Math.PI / 2]}>
              <cylinderGeometry args={[0.013, 0.013, armLength, 16]} />
              <meshStandardMaterial color="#333" />
            </mesh>
            <mesh
              ref={(node) => {
                if (node) propellers.current.push(node);
              }}
              position={[0, 0.065, 0]}
              rotation={[Math.PI / 2, 0, 0]}
            >
              <cylinderGeometry args={[propRadius, 0.01, 0.014, 8]} />
              <meshStandardMaterial color="#ffffff" transparent opacity={0.55} />
            </mesh>
            <Arrow args={[new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 0.3, 0), '#48ff89']} position={[0, -0.08, 0]} />
          </group>
        );
      })}
    </group>
  );
}

function TableModel({ design }: { design: Design }) {
  const length = Number(design.parameters.table_length_m || 1.6);
  const width = Number(design.parameters.table_width_m || 0.8);
  const height = Number(design.parameters.table_height_m || 0.75);
  const topThickness = Number(design.parameters.top_thickness_m || 0.03);
  const legSize = Number(design.parameters.leg_diameter_m || 0.05);

  const legY = (height - topThickness) / 2;
  const topY = height - topThickness / 2;
  const xOffset = length / 2 - legSize / 2;
  const zOffset = width / 2 - legSize / 2;

  return (
    <group>
      <mesh position={[0, topY, 0]}>
        <boxGeometry args={[length, topThickness, width]} />
        <meshStandardMaterial color="#6a4f3b" />
      </mesh>
      {[
        [xOffset, legY, zOffset],
        [-xOffset, legY, zOffset],
        [xOffset, legY, -zOffset],
        [-xOffset, legY, -zOffset],
      ].map((pos, idx) => (
        <mesh key={idx} position={pos as [number, number, number]}>
          <boxGeometry args={[legSize, height - topThickness, legSize]} />
          <meshStandardMaterial color="#4e3728" />
        </mesh>
      ))}
    </group>
  );
}

export default function DroneViewer({ design }: { design: Design | null }) {
  if (!design) {
    return <div className="panel" style={{ height: '100%', display: 'grid', placeItems: 'center' }}>Sélectionnez un design</div>;
  }

  const isTable = typeof design.parameters.table_length_m === 'number';

  return (
    <div className="panel" style={{ width: '100%', height: '100%' }}>
      <Canvas camera={{ position: [2.1, 1.4, 2.1], fov: 48 }}>
        <ambientLight intensity={0.6} />
        <directionalLight position={[6, 10, 4]} intensity={1.1} />
        {isTable ? <TableModel design={design} /> : <DroneModel design={design} />}
        <Grid args={[8, 8]} cellThickness={0.6} fadeDistance={20} />
        <OrbitControls makeDefault />
        <Environment preset="city" />
      </Canvas>
    </div>
  );
}

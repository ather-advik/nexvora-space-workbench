'use client';
import {Canvas,useFrame} from '@react-three/fiber';
import {OrbitControls} from '@react-three/drei';
import {useRef} from 'react';
import * as THREE from 'three';
function Vehicle({attitude,wheel}:{attitude:number[];wheel:number}){
  const bus=useRef<THREE.Group>(null); const rot=useRef<THREE.Mesh>(null);
  useFrame(()=>{if(bus.current&&attitude.length===4)bus.current.quaternion.set(attitude[1],attitude[2],attitude[3],attitude[0]);if(rot.current)rot.current.rotation.x=wheel});
  const navy='#263a4b', gold='#bcae72';
  return <group ref={bus}>
    <mesh><boxGeometry args={[1,1,1]}/><meshStandardMaterial color={navy} metalness={.68} roughness={.38}/></mesh>
    {[[-.58,0,0],[.58,0,0]].map(([x,y,z],i)=><group key={i} position={[x,y,z]}><mesh><boxGeometry args={[.16,1.08,.72]}/><meshStandardMaterial color="#203c54" metalness={.48} roughness={.45}/></mesh>{Array.from({length:4},(_,j)=><mesh key={j} position={[0,(j-1.5)*.26,.37]}><boxGeometry args={[.12,.018,.008]}/><meshStandardMaterial color="#72a8b8" emissive="#183b4a"/></mesh>)}</group>)}
    <mesh position={[0,.51,0]}><boxGeometry args={[.45,.025,.45]}/><meshStandardMaterial color={gold} metalness={.75} roughness={.25}/></mesh>
    <group ref={rot} position={[0,-.22,.12]}><mesh><cylinderGeometry args={[.17,.17,.18,32]}/><meshStandardMaterial color="#bdc6ca" metalness={.82} roughness={.22}/></mesh><mesh rotation={[Math.PI/2,0,0]}><torusGeometry args={[.19,.018,8,32]}/><meshStandardMaterial color="#d5a95a" metalness={.8}/></mesh></group>
    <mesh position={[.20,.24,.51]}><sphereGeometry args={[.035,16,16]}/><meshStandardMaterial color="#67d0ae" emissive="#1a725c"/></mesh>
  </group>
}
export default function CubeSatScene({attitude,wheel}:{attitude:number[];wheel:number}){return <div className="threeCanvas"><Canvas camera={{position:[2.8,2.3,3.5],fov:38}} gl={{antialias:true}}><color attach="background" args={['#101820']}/><ambientLight intensity={1.2}/><directionalLight position={[3,4,2]} intensity={2.1}/><directionalLight position={[-3,-2,-2]} intensity={.65}/><gridHelper args={[5,20,'#263746','#1c2832']}/><Vehicle attitude={attitude} wheel={wheel}/><OrbitControls enablePan={false} minDistance={2} maxDistance={8}/></Canvas></div>}

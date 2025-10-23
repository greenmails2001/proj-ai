<script lang="ts">
import { onMount, onDestroy } from 'svelte';

let canvas: HTMLCanvasElement;
let animationFrameId: number | null = null;

// Three.js will be dynamically imported; keep types loose to avoid requiring local typings
let THREE: any = null;

let renderer: any = null;
let scene: any = null;
let camera: any = null;
let lines: any = null;
let lineGeometry: any = null;
let lineMaterial: any = null;

type ParticleGroup = any;

let particles: ParticleGroup[] = [];
let mouse = { x: 0, y: 0 };
let clock: any = null;
let visibilityListener: (() => void) | null = null;

function init() {
  if (!THREE || !canvas) return;

  scene = new THREE.Scene();
  // Background color underneath; canvas is alpha so it blends with page bg
  scene.background = null;

  camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
  camera.position.z = 50;

  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

  clock = new THREE.Clock();

  createParticles();
  createConnectionLines();

  window.addEventListener('resize', onWindowResize, { passive: true });
  document.addEventListener('mousemove', onMouseMove, { passive: true });

  const handleVisibility = () => {
    if (document.hidden) {
      if (animationFrameId !== null) {
        cancelAnimationFrame(animationFrameId);
        animationFrameId = null;
      }
    } else {
      animate();
    }
  };
  document.addEventListener('visibilitychange', handleVisibility);
  visibilityListener = () => document.removeEventListener('visibilitychange', handleVisibility);

  animate();
}

function onWindowResize() {
  if (!renderer || !camera) return;
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
}

function onMouseMove(event: MouseEvent) {
  mouse.x = event.clientX / window.innerWidth;
  mouse.y = event.clientY / window.innerHeight;
}

// Hàm kiểm tra và đẩy object ra khỏi vùng form login (trung tâm màn hình)
function avoidFormArea(position: any) {
  // Vùng form khoảng ±10 units theo trục X và ±8 units theo trục Y (trung tâm màn hình)
  const formZoneX = 15;
  const formZoneY = 12;
  const pushForce = 0.15;

  if (Math.abs(position.x) < formZoneX && Math.abs(position.y) < formZoneY && position.z > -5) {
    // Đẩy object ra xa khỏi trung tâm
    const dirX = position.x === 0 ? (Math.random() - 0.5) : position.x;
    const dirY = position.y === 0 ? (Math.random() - 0.5) : position.y;

    position.x += Math.sign(dirX) * pushForce;
    position.y += Math.sign(dirY) * pushForce;
  }
}


function createPyramidGeometry(size: number) {
  if (!THREE) return null;
  
  const geometry = new THREE.BufferGeometry();
  
  // Create pyramid vertices - ensure valid positions
  const vertices = new Float32Array([
    // Apex vertex
    0, size, 0,             // 0: apex
    // Base vertices  
    -size, -size, size,     // 1: bottom left
    size, -size, size,       // 2: bottom right
    size, -size, -size,      // 3: top right
    -size, -size, -size      // 4: top left
  ]);
  
  // Define faces (triangles) - each face has 3 vertices
  const indices = new Uint16Array([
    // Base square (2 triangles)
    1, 2, 3,
    1, 3, 4,
    // Side faces
    0, 1, 2,  // front face
    0, 2, 3,  // right face
    0, 3, 4,  // back face
    0, 4, 1   // left face
  ]);
  
  // Ensure geometry has valid attributes
  geometry.setAttribute('position', new THREE.BufferAttribute(vertices, 3));
  geometry.setIndex(new THREE.BufferAttribute(indices, 1));
  geometry.computeVertexNormals();

  // Validate geometry before returning
  if (!geometry.attributes.position || geometry.attributes.position.count === 0) {
    console.warn("⚠️ Invalid pyramid geometry created");
    return null;
  }

  // Ensure index attribute is properly set for wireframe rendering
  if (!geometry.index) {
    console.warn("⚠️ Geometry missing index attribute");
    return null;
  }

  return geometry;
}

function createParticles() {
  if (!THREE || !scene) return;
  particles = [];

  // Debug: Check for invalid geometries
  const validateGeometry = (obj: any) => {
    if (obj.isMesh && (!obj.geometry || !obj.geometry.attributes?.position)) {
      console.warn("⚠️ Invalid geometry detected:", obj);
      return false;
    }
    return true;
  };

  const pyramidCount = 16; // số lượng hình chóp (tăng 33%)
  const blueColors = [
    0x03a9f4, // light blue
    0x0288d1, 
    0x0277bd,
    0x0264a8,
    0x01579b, // dark blue
    0x00bcd4,
    0x0097a7,
    0x006064,
    0x4fc3f7,
    0x29b6f6
  ];

  for (let i = 0; i < pyramidCount; i++) {
    const size = 1.5 + Math.random() * 1.5; // kích thước ngẫu nhiên
    const geometry = createPyramidGeometry(size);
    if (!geometry) {
      console.warn("⚠️ Failed to create pyramid geometry, skipping");
      continue;
    }

    const pyramidGroup = new THREE!.Group();

    const faceColor = blueColors[Math.floor(Math.random() * blueColors.length)];

    // Ensure geometry has index before creating mesh
    if (!geometry.index || !geometry.attributes.position) {
      console.warn("⚠️ Invalid geometry attributes, skipping");
      geometry.dispose();
      continue;
    }

    // Tạo geometry cho mặt đáy (có tô màu)
    const baseGeometry = new THREE!.BufferGeometry();
    const baseVertices = new Float32Array([
      -size, -size, size,
      size, -size, size,
      size, -size, -size,
      -size, -size, -size
    ]);
    const baseIndices = new Uint16Array([0, 1, 2, 0, 2, 3]);
    baseGeometry.setAttribute('position', new THREE!.BufferAttribute(baseVertices, 3));
    baseGeometry.setIndex(new THREE!.BufferAttribute(baseIndices, 1));
    baseGeometry.computeVertexNormals();

    // Material cho mặt đáy - có tô màu solid
    const baseMaterial = new THREE!.MeshBasicMaterial({
      color: faceColor,
      transparent: true,
      opacity: 0.7,
      side: THREE!.DoubleSide
    });
    const baseMesh = new THREE!.Mesh(baseGeometry, baseMaterial);
    pyramidGroup.add(baseMesh);

    // Material wireframe cho 4 mặt bên - không tô màu
    const wireframeMaterial = new THREE!.MeshBasicMaterial({
      color: faceColor,
      wireframe: true,
      transparent: true,
      opacity: 0.6,
      side: THREE!.DoubleSide
    });
    const wireframeMesh = new THREE!.Mesh(geometry, wireframeMaterial);
    pyramidGroup.add(wireframeMesh);

    // Validate mesh before adding to scene
    if (!validateGeometry(wireframeMesh) || !validateGeometry(baseMesh)) {
      console.warn("⚠️ Invalid pyramid mesh, skipping");
      continue;
    }

    // Random position within screen bounds - wider distribution
    // Tránh vùng form ở trung tâm ngay từ đầu
    let posX = (Math.random() - 0.5) * 80;
    let posY = (Math.random() - 0.5) * 50;

    // Nếu vị trí trong vùng form, đẩy ra ngoài
    if (Math.abs(posX) < 15 && Math.abs(posY) < 12) {
      posX = posX > 0 ? posX + 15 : posX - 15;
      posY = posY > 0 ? posY + 12 : posY - 12;
    }

    pyramidGroup.position.x = posX;
    pyramidGroup.position.y = posY;
    pyramidGroup.position.z = (Math.random() - 0.5) * 40;

    // Random rotation
    pyramidGroup.rotation.x = Math.random() * Math.PI * 2;
    pyramidGroup.rotation.y = Math.random() * Math.PI * 2;
    pyramidGroup.rotation.z = Math.random() * Math.PI * 2;

    // Store user data for animation
    (pyramidGroup as any).userData = {
      velocity: new THREE!.Vector3(
        (Math.random() - 0.5) * 0.02,
        (Math.random() - 0.5) * 0.02,
        (Math.random() - 0.5) * 0.01
      ),
      rotationSpeed: {
        x: (Math.random() - 0.5) * 0.02,
        y: (Math.random() - 0.5) * 0.02,
        z: (Math.random() - 0.5) * 0.02
      },
      originalPosition: pyramidGroup.position.clone(),
      phase: Math.random() * Math.PI * 2,
      size: size,
      faceColor: faceColor,
      spawnTime: Date.now(),
      lifetime: 15000 + Math.random() * 10000 // 15-25 seconds
    };

    particles.push(pyramidGroup);
    scene.add(pyramidGroup);
  }

  // Final validation of all geometries
  scene.traverse(obj => {
    if (obj.isMesh && (!obj.geometry || !obj.geometry.attributes?.position)) {
      console.warn("⚠️ Invalid geometry detected:", obj);
    }
  });
  
  console.log("✅ All geometries validated");
}

function createConnectionLines() {
  if (!THREE || !scene) return;
  lineGeometry = new THREE!.BufferGeometry();
  lineMaterial = new THREE!.LineBasicMaterial({ transparent: true, opacity: 0.3, vertexColors: true });
  lines = new THREE!.LineSegments(lineGeometry, lineMaterial);
  scene.add(lines);
}

function updateConnections() {
  if (!THREE || !lineGeometry) return;
  const positions: number[] = [];
  const colors: number[] = [];
  const maxDistance = 15;

  const connectionBlues = [
    new THREE!.Color(0x03a9f4),
    new THREE!.Color(0x0288d1),
    new THREE!.Color(0x0277bd),
    new THREE!.Color(0x00bcd4),
    new THREE!.Color(0x0097a7),
    new THREE!.Color(0x4fc3f7),
    new THREE!.Color(0x29b6f6)
  ];

  for (let i = 0; i < particles.length; i++) {
    for (let j = i + 1; j < particles.length; j++) {
      const a = particles[i];
      const b = particles[j];
      const distance = a.position.distanceTo(b.position);
      if (distance < maxDistance) {
        // Always show connections for pyramids
        positions.push(a.position.x, a.position.y, a.position.z, b.position.x, b.position.y, b.position.z);

        // Use pyramid colors
        const colorA = new THREE!.Color(a.userData.faceColor).multiplyScalar(0.6);
        const colorB = new THREE!.Color(b.userData.faceColor).multiplyScalar(0.6);
        colors.push(colorA.r, colorA.g, colorA.b, colorB.r, colorB.g, colorB.b);
      }
    }
  }

  lineGeometry.setAttribute('position', new THREE!.Float32BufferAttribute(positions, 3));
  lineGeometry.setAttribute('color', new THREE!.Float32BufferAttribute(colors, 3));
}

function updateParticles() {
  if (!THREE || !clock) return;
  const time = clock.getElapsedTime();
  const currentTime = Date.now();

  // Check for pyramids that need to be removed
  const pyramidsToRemove = [];
  particles.forEach((pyramid, index) => {
    const userData = pyramid.userData;
    if (currentTime - userData.spawnTime > userData.lifetime) {
      pyramidsToRemove.push(index);
    }
  });

  // Remove old pyramids
  pyramidsToRemove.reverse().forEach(index => {
    const pyramid = particles[index];
    // Properly dispose geometries and materials
    pyramid.traverse((obj: any) => {
      if (obj.geometry) obj.geometry.dispose();
      if (obj.material) obj.material.dispose();
    });
    scene.remove(pyramid);
    particles.splice(index, 1);
  });

  // Spawn new pyramids if needed (tăng từ 8 lên 12)
  if (particles.length < 12 && Math.random() < 0.02) {
    spawnNewPyramid();
  }

  // Update existing pyramids
  particles.forEach((pyramid, index) => {
    const userData = pyramid.userData;

    // Movement animation
    pyramid.position.x += userData.velocity.x;
    pyramid.position.y += userData.velocity.y;
    pyramid.position.z += userData.velocity.z;

    // Floating motion
    pyramid.position.y += Math.sin(time * 0.5 + userData.phase) * 0.01;
    pyramid.position.x += Math.cos(time * 0.3 + userData.phase) * 0.005;

    // Rotation
    pyramid.rotation.x += userData.rotationSpeed.x;
    pyramid.rotation.y += userData.rotationSpeed.y;
    pyramid.rotation.z += userData.rotationSpeed.z;

    // Keep within screen bounds - wider boundaries
    if (pyramid.position.x > 40) pyramid.position.x = -40;
    if (pyramid.position.x < -40) pyramid.position.x = 40;
    if (pyramid.position.y > 25) pyramid.position.y = -25;
    if (pyramid.position.y < -25) pyramid.position.y = 25;
    if (pyramid.position.z > 20) pyramid.position.z = -20;
    if (pyramid.position.z < -20) pyramid.position.z = 20;

    // Mouse interaction
    const mouseInfluence = 3;
    const mouseVector = new THREE!.Vector3((mouse.x - 0.5) * mouseInfluence, -(mouse.y - 0.5) * mouseInfluence, 0);
    const distanceToMouse = pyramid.position.distanceTo(mouseVector);
    
    if (distanceToMouse < 3) {
      const direction = pyramid.position.clone().sub(mouseVector).normalize();
      pyramid.position.add(direction.multiplyScalar(0.02));
      userData.rotationSpeed.x *= 1.05;
      userData.rotationSpeed.y *= 1.05;
      userData.rotationSpeed.z *= 1.05;
    }

    // Avoid form area - đẩy object ra khỏi vùng form login
    avoidFormArea(pyramid.position);

    // Scale animation
    const scaleBase = 0.8 + Math.sin(time * 0.8 + index * 0.5) * 0.2;
    pyramid.scale.setScalar(scaleBase);
  });
}

function spawnNewPyramid() {
  if (!THREE || !scene) return;

  const size = 1.5 + Math.random() * 1.5;
  const geometry = createPyramidGeometry(size);
  if (!geometry) {
    console.warn("⚠️ Failed to create spawned pyramid geometry");
    return;
  }

  const pyramidGroup = new THREE!.Group();

  const blueColors = [0x03a9f4, 0x0288d1, 0x0277bd, 0x0264a8, 0x01579b, 0x00bcd4, 0x0097a7, 0x006064, 0x4fc3f7, 0x29b6f6];
  const faceColor = blueColors[Math.floor(Math.random() * blueColors.length)];

  // Ensure geometry has index before creating mesh
  if (!geometry.index || !geometry.attributes.position) {
    console.warn("⚠️ Invalid spawned geometry attributes");
    geometry.dispose();
    return;
  }

  // Tạo geometry cho mặt đáy (có tô màu)
  const baseGeometry = new THREE!.BufferGeometry();
  const baseVertices = new Float32Array([
    -size, -size, size,
    size, -size, size,
    size, -size, -size,
    -size, -size, -size
  ]);
  const baseIndices = new Uint16Array([0, 1, 2, 0, 2, 3]);
  baseGeometry.setAttribute('position', new THREE!.BufferAttribute(baseVertices, 3));
  baseGeometry.setIndex(new THREE!.BufferAttribute(baseIndices, 1));
  baseGeometry.computeVertexNormals();

  // Material cho mặt đáy - có tô màu solid
  const baseMaterial = new THREE!.MeshBasicMaterial({
    color: faceColor,
    transparent: true,
    opacity: 0.7,
    side: THREE!.DoubleSide
  });
  const baseMesh = new THREE!.Mesh(baseGeometry, baseMaterial);
  pyramidGroup.add(baseMesh);

  // Material wireframe cho 4 mặt bên - không tô màu
  const wireframeMaterial = new THREE!.MeshBasicMaterial({
    color: faceColor,
    wireframe: true,
    transparent: true,
    opacity: 0.6,
    side: THREE!.DoubleSide
  });
  const wireframeMesh = new THREE!.Mesh(geometry, wireframeMaterial);
  pyramidGroup.add(wireframeMesh);

  // Validate mesh before adding to scene
  if (!wireframeMesh.geometry || !wireframeMesh.geometry.attributes?.position) {
    console.warn("⚠️ Invalid spawned pyramid mesh, skipping");
    geometry.dispose();
    baseMaterial.dispose();
    wireframeMaterial.dispose();
    return;
  }

  // Random position - wider distribution
  // Tránh vùng form ở trung tâm ngay từ đầu
  let posX = (Math.random() - 0.5) * 80;
  let posY = (Math.random() - 0.5) * 50;

  // Nếu vị trí trong vùng form, đẩy ra ngoài
  if (Math.abs(posX) < 15 && Math.abs(posY) < 12) {
    posX = posX > 0 ? posX + 15 : posX - 15;
    posY = posY > 0 ? posY + 12 : posY - 12;
  }

  pyramidGroup.position.x = posX;
  pyramidGroup.position.y = posY;
  pyramidGroup.position.z = (Math.random() - 0.5) * 40;

  // Random rotation
  pyramidGroup.rotation.x = Math.random() * Math.PI * 2;
  pyramidGroup.rotation.y = Math.random() * Math.PI * 2;
  pyramidGroup.rotation.z = Math.random() * Math.PI * 2;

  // Store user data
  (pyramidGroup as any).userData = {
    velocity: new THREE!.Vector3(
      (Math.random() - 0.5) * 0.02,
      (Math.random() - 0.5) * 0.02,
      (Math.random() - 0.5) * 0.01
    ),
    rotationSpeed: {
      x: (Math.random() - 0.5) * 0.02,
      y: (Math.random() - 0.5) * 0.02,
      z: (Math.random() - 0.5) * 0.02
    },
    originalPosition: pyramidGroup.position.clone(),
    phase: Math.random() * Math.PI * 2,
    size: size,
    faceColor: faceColor,
    spawnTime: Date.now(),
    lifetime: 15000 + Math.random() * 10000
  };

  particles.push(pyramidGroup);
  scene.add(pyramidGroup);
}

function animate() {
  if (!renderer || !scene || !camera) return;
  
  // Guard: Check for invalid geometries before rendering
  if (scene.children.some(obj => obj.isMesh && (!obj.geometry?.attributes?.position))) {
    console.warn("⚠️ Invalid geometry detected, skipping render");
    animationFrameId = requestAnimationFrame(animate);
    return;
  }
  
  animationFrameId = requestAnimationFrame(animate);
  updateParticles();
  updateConnections();
  renderer.render(scene, camera);
}

function cleanup() {
  if (animationFrameId !== null) {
    cancelAnimationFrame(animationFrameId);
    animationFrameId = null;
  }
  window.removeEventListener('resize', onWindowResize as any);
  document.removeEventListener('mousemove', onMouseMove as any);
  if (visibilityListener) visibilityListener();
  if (scene) {
    particles.forEach((p) => {
      p.traverse((obj: any) => {
        const m = (obj as any).material;
        const g = (obj as any).geometry;
        if (m && typeof m.dispose === 'function') m.dispose();
        if (g && typeof g.dispose === 'function') g.dispose();
      });
      scene!.remove(p);
    });
    particles = [];
  }
  if (lines && scene) {
    scene.remove(lines);
  }
  lineGeometry?.dispose();
  lineMaterial?.dispose();
  renderer?.dispose();
  renderer = null;
  scene = null;
  camera = null;
}

onMount(async () => {
  try {
    // @ts-ignore - dynamic import type satisfied above
    THREE = await import('three');
    init();
  } catch (e) {
    // Fail silently; login form must remain usable even if WebGL is unavailable
    // console.warn('Three.js init failed', e);
  }
});

onDestroy(() => {
  cleanup();
});
</script>

<canvas bind:this={canvas} class="three-bg" aria-hidden="true"></canvas>

<style>
.three-bg {
  position: fixed;
  inset: 0;
  width: 100vw;
  height: 100vh;
  z-index: 1;
  pointer-events: none;
}
</style>


"use strict";(self.webpackChunk_N_E=self.webpackChunk_N_E||[]).push([[322],{4814:(e,t,n)=>{n.d(t,{r:()=>i});let i=parseInt(n(5339).sPf.replace(/\D+/g,""))},7322:(e,t,n)=>{let i,r;n.r(t),n.d(t,{default:()=>H});var o=n(5155),a=n(8945),s=n(2115),l=n(5339),c=n(6595);let d=new l.NRn,f=new l.Pq0;class u extends l.CmU{constructor(){super(),this.isLineSegmentsGeometry=!0,this.type="LineSegmentsGeometry",this.setIndex([0,2,1,2,3,1,2,4,3,4,5,3,4,6,5,6,7,5]),this.setAttribute("position",new l.qtW([-1,2,0,1,2,0,-1,1,0,1,1,0,-1,0,0,1,0,0,-1,-1,0,1,-1,0],3)),this.setAttribute("uv",new l.qtW([-1,2,1,2,-1,1,1,1,-1,-1,1,-1,-1,-2,1,-2],2))}applyMatrix4(e){let t=this.attributes.instanceStart,n=this.attributes.instanceEnd;return void 0!==t&&(t.applyMatrix4(e),n.applyMatrix4(e),t.needsUpdate=!0),null!==this.boundingBox&&this.computeBoundingBox(),null!==this.boundingSphere&&this.computeBoundingSphere(),this}setPositions(e){let t;e instanceof Float32Array?t=e:Array.isArray(e)&&(t=new Float32Array(e));let n=new l.LuO(t,6,1);return this.setAttribute("instanceStart",new l.eHs(n,3,0)),this.setAttribute("instanceEnd",new l.eHs(n,3,3)),this.computeBoundingBox(),this.computeBoundingSphere(),this}setColors(e,t=3){let n;e instanceof Float32Array?n=e:Array.isArray(e)&&(n=new Float32Array(e));let i=new l.LuO(n,2*t,1);return this.setAttribute("instanceColorStart",new l.eHs(i,t,0)),this.setAttribute("instanceColorEnd",new l.eHs(i,t,t)),this}fromWireframeGeometry(e){return this.setPositions(e.attributes.position.array),this}fromEdgesGeometry(e){return this.setPositions(e.attributes.position.array),this}fromMesh(e){return this.fromWireframeGeometry(new l.XJ7(e.geometry)),this}fromLineSegments(e){let t=e.geometry;return this.setPositions(t.attributes.position.array),this}computeBoundingBox(){null===this.boundingBox&&(this.boundingBox=new l.NRn);let e=this.attributes.instanceStart,t=this.attributes.instanceEnd;void 0!==e&&void 0!==t&&(this.boundingBox.setFromBufferAttribute(e),d.setFromBufferAttribute(t),this.boundingBox.union(d))}computeBoundingSphere(){null===this.boundingSphere&&(this.boundingSphere=new l.iyt),null===this.boundingBox&&this.computeBoundingBox();let e=this.attributes.instanceStart,t=this.attributes.instanceEnd;if(void 0!==e&&void 0!==t){let n=this.boundingSphere.center;this.boundingBox.getCenter(n);let i=0;for(let r=0,o=e.count;r<o;r++)f.fromBufferAttribute(e,r),i=Math.max(i,n.distanceToSquared(f)),f.fromBufferAttribute(t,r),i=Math.max(i,n.distanceToSquared(f));this.boundingSphere.radius=Math.sqrt(i),isNaN(this.boundingSphere.radius)&&console.error("THREE.LineSegmentsGeometry.computeBoundingSphere(): Computed radius is NaN. The instanced position data is likely to have NaN values.",this)}}toJSON(){}applyMatrix(e){return console.warn("THREE.LineSegmentsGeometry: applyMatrix() has been renamed to applyMatrix4()."),this.applyMatrix4(e)}}var p=n(7548),h=n(4814);class m extends l.BKk{constructor(e){super({type:"LineMaterial",uniforms:l.LlO.clone(l.LlO.merge([p.UniformsLib.common,p.UniformsLib.fog,{worldUnits:{value:1},linewidth:{value:1},resolution:{value:new l.I9Y(1,1)},dashOffset:{value:0},dashScale:{value:1},dashSize:{value:1},gapSize:{value:1}}])),vertexShader:`
				#include <common>
				#include <fog_pars_vertex>
				#include <logdepthbuf_pars_vertex>
				#include <clipping_planes_pars_vertex>

				uniform float linewidth;
				uniform vec2 resolution;

				attribute vec3 instanceStart;
				attribute vec3 instanceEnd;

				#ifdef USE_COLOR
					#ifdef USE_LINE_COLOR_ALPHA
						varying vec4 vLineColor;
						attribute vec4 instanceColorStart;
						attribute vec4 instanceColorEnd;
					#else
						varying vec3 vLineColor;
						attribute vec3 instanceColorStart;
						attribute vec3 instanceColorEnd;
					#endif
				#endif

				#ifdef WORLD_UNITS

					varying vec4 worldPos;
					varying vec3 worldStart;
					varying vec3 worldEnd;

					#ifdef USE_DASH

						varying vec2 vUv;

					#endif

				#else

					varying vec2 vUv;

				#endif

				#ifdef USE_DASH

					uniform float dashScale;
					attribute float instanceDistanceStart;
					attribute float instanceDistanceEnd;
					varying float vLineDistance;

				#endif

				void trimSegment( const in vec4 start, inout vec4 end ) {

					// trim end segment so it terminates between the camera plane and the near plane

					// conservative estimate of the near plane
					float a = projectionMatrix[ 2 ][ 2 ]; // 3nd entry in 3th column
					float b = projectionMatrix[ 3 ][ 2 ]; // 3nd entry in 4th column
					float nearEstimate = - 0.5 * b / a;

					float alpha = ( nearEstimate - start.z ) / ( end.z - start.z );

					end.xyz = mix( start.xyz, end.xyz, alpha );

				}

				void main() {

					#ifdef USE_COLOR

						vLineColor = ( position.y < 0.5 ) ? instanceColorStart : instanceColorEnd;

					#endif

					#ifdef USE_DASH

						vLineDistance = ( position.y < 0.5 ) ? dashScale * instanceDistanceStart : dashScale * instanceDistanceEnd;
						vUv = uv;

					#endif

					float aspect = resolution.x / resolution.y;

					// camera space
					vec4 start = modelViewMatrix * vec4( instanceStart, 1.0 );
					vec4 end = modelViewMatrix * vec4( instanceEnd, 1.0 );

					#ifdef WORLD_UNITS

						worldStart = start.xyz;
						worldEnd = end.xyz;

					#else

						vUv = uv;

					#endif

					// special case for perspective projection, and segments that terminate either in, or behind, the camera plane
					// clearly the gpu firmware has a way of addressing this issue when projecting into ndc space
					// but we need to perform ndc-space calculations in the shader, so we must address this issue directly
					// perhaps there is a more elegant solution -- WestLangley

					bool perspective = ( projectionMatrix[ 2 ][ 3 ] == - 1.0 ); // 4th entry in the 3rd column

					if ( perspective ) {

						if ( start.z < 0.0 && end.z >= 0.0 ) {

							trimSegment( start, end );

						} else if ( end.z < 0.0 && start.z >= 0.0 ) {

							trimSegment( end, start );

						}

					}

					// clip space
					vec4 clipStart = projectionMatrix * start;
					vec4 clipEnd = projectionMatrix * end;

					// ndc space
					vec3 ndcStart = clipStart.xyz / clipStart.w;
					vec3 ndcEnd = clipEnd.xyz / clipEnd.w;

					// direction
					vec2 dir = ndcEnd.xy - ndcStart.xy;

					// account for clip-space aspect ratio
					dir.x *= aspect;
					dir = normalize( dir );

					#ifdef WORLD_UNITS

						// get the offset direction as perpendicular to the view vector
						vec3 worldDir = normalize( end.xyz - start.xyz );
						vec3 offset;
						if ( position.y < 0.5 ) {

							offset = normalize( cross( start.xyz, worldDir ) );

						} else {

							offset = normalize( cross( end.xyz, worldDir ) );

						}

						// sign flip
						if ( position.x < 0.0 ) offset *= - 1.0;

						float forwardOffset = dot( worldDir, vec3( 0.0, 0.0, 1.0 ) );

						// don't extend the line if we're rendering dashes because we
						// won't be rendering the endcaps
						#ifndef USE_DASH

							// extend the line bounds to encompass  endcaps
							start.xyz += - worldDir * linewidth * 0.5;
							end.xyz += worldDir * linewidth * 0.5;

							// shift the position of the quad so it hugs the forward edge of the line
							offset.xy -= dir * forwardOffset;
							offset.z += 0.5;

						#endif

						// endcaps
						if ( position.y > 1.0 || position.y < 0.0 ) {

							offset.xy += dir * 2.0 * forwardOffset;

						}

						// adjust for linewidth
						offset *= linewidth * 0.5;

						// set the world position
						worldPos = ( position.y < 0.5 ) ? start : end;
						worldPos.xyz += offset;

						// project the worldpos
						vec4 clip = projectionMatrix * worldPos;

						// shift the depth of the projected points so the line
						// segments overlap neatly
						vec3 clipPose = ( position.y < 0.5 ) ? ndcStart : ndcEnd;
						clip.z = clipPose.z * clip.w;

					#else

						vec2 offset = vec2( dir.y, - dir.x );
						// undo aspect ratio adjustment
						dir.x /= aspect;
						offset.x /= aspect;

						// sign flip
						if ( position.x < 0.0 ) offset *= - 1.0;

						// endcaps
						if ( position.y < 0.0 ) {

							offset += - dir;

						} else if ( position.y > 1.0 ) {

							offset += dir;

						}

						// adjust for linewidth
						offset *= linewidth;

						// adjust for clip-space to screen-space conversion // maybe resolution should be based on viewport ...
						offset /= resolution.y;

						// select end
						vec4 clip = ( position.y < 0.5 ) ? clipStart : clipEnd;

						// back to clip space
						offset *= clip.w;

						clip.xy += offset;

					#endif

					gl_Position = clip;

					vec4 mvPosition = ( position.y < 0.5 ) ? start : end; // this is an approximation

					#include <logdepthbuf_vertex>
					#include <clipping_planes_vertex>
					#include <fog_vertex>

				}
			`,fragmentShader:`
				uniform vec3 diffuse;
				uniform float opacity;
				uniform float linewidth;

				#ifdef USE_DASH

					uniform float dashOffset;
					uniform float dashSize;
					uniform float gapSize;

				#endif

				varying float vLineDistance;

				#ifdef WORLD_UNITS

					varying vec4 worldPos;
					varying vec3 worldStart;
					varying vec3 worldEnd;

					#ifdef USE_DASH

						varying vec2 vUv;

					#endif

				#else

					varying vec2 vUv;

				#endif

				#include <common>
				#include <fog_pars_fragment>
				#include <logdepthbuf_pars_fragment>
				#include <clipping_planes_pars_fragment>

				#ifdef USE_COLOR
					#ifdef USE_LINE_COLOR_ALPHA
						varying vec4 vLineColor;
					#else
						varying vec3 vLineColor;
					#endif
				#endif

				vec2 closestLineToLine(vec3 p1, vec3 p2, vec3 p3, vec3 p4) {

					float mua;
					float mub;

					vec3 p13 = p1 - p3;
					vec3 p43 = p4 - p3;

					vec3 p21 = p2 - p1;

					float d1343 = dot( p13, p43 );
					float d4321 = dot( p43, p21 );
					float d1321 = dot( p13, p21 );
					float d4343 = dot( p43, p43 );
					float d2121 = dot( p21, p21 );

					float denom = d2121 * d4343 - d4321 * d4321;

					float numer = d1343 * d4321 - d1321 * d4343;

					mua = numer / denom;
					mua = clamp( mua, 0.0, 1.0 );
					mub = ( d1343 + d4321 * ( mua ) ) / d4343;
					mub = clamp( mub, 0.0, 1.0 );

					return vec2( mua, mub );

				}

				void main() {

					#include <clipping_planes_fragment>

					#ifdef USE_DASH

						if ( vUv.y < - 1.0 || vUv.y > 1.0 ) discard; // discard endcaps

						if ( mod( vLineDistance + dashOffset, dashSize + gapSize ) > dashSize ) discard; // todo - FIX

					#endif

					float alpha = opacity;

					#ifdef WORLD_UNITS

						// Find the closest points on the view ray and the line segment
						vec3 rayEnd = normalize( worldPos.xyz ) * 1e5;
						vec3 lineDir = worldEnd - worldStart;
						vec2 params = closestLineToLine( worldStart, worldEnd, vec3( 0.0, 0.0, 0.0 ), rayEnd );

						vec3 p1 = worldStart + lineDir * params.x;
						vec3 p2 = rayEnd * params.y;
						vec3 delta = p1 - p2;
						float len = length( delta );
						float norm = len / linewidth;

						#ifndef USE_DASH

							#ifdef USE_ALPHA_TO_COVERAGE

								float dnorm = fwidth( norm );
								alpha = 1.0 - smoothstep( 0.5 - dnorm, 0.5 + dnorm, norm );

							#else

								if ( norm > 0.5 ) {

									discard;

								}

							#endif

						#endif

					#else

						#ifdef USE_ALPHA_TO_COVERAGE

							// artifacts appear on some hardware if a derivative is taken within a conditional
							float a = vUv.x;
							float b = ( vUv.y > 0.0 ) ? vUv.y - 1.0 : vUv.y + 1.0;
							float len2 = a * a + b * b;
							float dlen = fwidth( len2 );

							if ( abs( vUv.y ) > 1.0 ) {

								alpha = 1.0 - smoothstep( 1.0 - dlen, 1.0 + dlen, len2 );

							}

						#else

							if ( abs( vUv.y ) > 1.0 ) {

								float a = vUv.x;
								float b = ( vUv.y > 0.0 ) ? vUv.y - 1.0 : vUv.y + 1.0;
								float len2 = a * a + b * b;

								if ( len2 > 1.0 ) discard;

							}

						#endif

					#endif

					vec4 diffuseColor = vec4( diffuse, alpha );
					#ifdef USE_COLOR
						#ifdef USE_LINE_COLOR_ALPHA
							diffuseColor *= vLineColor;
						#else
							diffuseColor.rgb *= vLineColor;
						#endif
					#endif

					#include <logdepthbuf_fragment>

					gl_FragColor = diffuseColor;

					#include <tonemapping_fragment>
					#include <${h.r>=154?"colorspace_fragment":"encodings_fragment"}>
					#include <fog_fragment>
					#include <premultiplied_alpha_fragment>

				}
			`,clipping:!0}),this.isLineMaterial=!0,this.onBeforeCompile=function(){this.transparent?this.defines.USE_LINE_COLOR_ALPHA="1":delete this.defines.USE_LINE_COLOR_ALPHA},Object.defineProperties(this,{color:{enumerable:!0,get:function(){return this.uniforms.diffuse.value},set:function(e){this.uniforms.diffuse.value=e}},worldUnits:{enumerable:!0,get:function(){return"WORLD_UNITS"in this.defines},set:function(e){!0===e?this.defines.WORLD_UNITS="":delete this.defines.WORLD_UNITS}},linewidth:{enumerable:!0,get:function(){return this.uniforms.linewidth.value},set:function(e){this.uniforms.linewidth.value=e}},dashed:{enumerable:!0,get:function(){return"USE_DASH"in this.defines},set(e){!!e!="USE_DASH"in this.defines&&(this.needsUpdate=!0),!0===e?this.defines.USE_DASH="":delete this.defines.USE_DASH}},dashScale:{enumerable:!0,get:function(){return this.uniforms.dashScale.value},set:function(e){this.uniforms.dashScale.value=e}},dashSize:{enumerable:!0,get:function(){return this.uniforms.dashSize.value},set:function(e){this.uniforms.dashSize.value=e}},dashOffset:{enumerable:!0,get:function(){return this.uniforms.dashOffset.value},set:function(e){this.uniforms.dashOffset.value=e}},gapSize:{enumerable:!0,get:function(){return this.uniforms.gapSize.value},set:function(e){this.uniforms.gapSize.value=e}},opacity:{enumerable:!0,get:function(){return this.uniforms.opacity.value},set:function(e){this.uniforms.opacity.value=e}},resolution:{enumerable:!0,get:function(){return this.uniforms.resolution.value},set:function(e){this.uniforms.resolution.value.copy(e)}},alphaToCoverage:{enumerable:!0,get:function(){return"USE_ALPHA_TO_COVERAGE"in this.defines},set:function(e){!!e!="USE_ALPHA_TO_COVERAGE"in this.defines&&(this.needsUpdate=!0),!0===e?(this.defines.USE_ALPHA_TO_COVERAGE="",this.extensions.derivatives=!0):(delete this.defines.USE_ALPHA_TO_COVERAGE,this.extensions.derivatives=!1)}}}),this.setValues(e)}}let v=h.r>=125?"uv1":"uv2",y=new l.IUQ,g=new l.Pq0,w=new l.Pq0,S=new l.IUQ,x=new l.IUQ,b=new l.IUQ,E=new l.Pq0,_=new l.kn4,L=new l.cZY,A=new l.Pq0,M=new l.NRn,z=new l.iyt,U=new l.IUQ;function C(e,t,n){return U.set(0,0,-t,1).applyMatrix4(e.projectionMatrix),U.multiplyScalar(1/U.w),U.x=r/n.width,U.y=r/n.height,U.applyMatrix4(e.projectionMatrixInverse),U.multiplyScalar(1/U.w),Math.abs(Math.max(U.x,U.y))}class P extends l.eaF{constructor(e=new u,t=new m({color:0xffffff*Math.random()})){super(e,t),this.isLineSegments2=!0,this.type="LineSegments2"}computeLineDistances(){let e=this.geometry,t=e.attributes.instanceStart,n=e.attributes.instanceEnd,i=new Float32Array(2*t.count);for(let e=0,r=0,o=t.count;e<o;e++,r+=2)g.fromBufferAttribute(t,e),w.fromBufferAttribute(n,e),i[r]=0===r?0:i[r-1],i[r+1]=i[r]+g.distanceTo(w);let r=new l.LuO(i,2,1);return e.setAttribute("instanceDistanceStart",new l.eHs(r,1,0)),e.setAttribute("instanceDistanceEnd",new l.eHs(r,1,1)),this}raycast(e,t){let n,o,a=this.material.worldUnits,s=e.camera;null!==s||a||console.error('LineSegments2: "Raycaster.camera" needs to be set in order to raycast against LineSegments2 while worldUnits is set to false.');let c=void 0!==e.params.Line2&&e.params.Line2.threshold||0;i=e.ray;let d=this.matrixWorld,f=this.geometry,u=this.material;if(r=u.linewidth+c,null===f.boundingSphere&&f.computeBoundingSphere(),z.copy(f.boundingSphere).applyMatrix4(d),a)n=.5*r;else{let e=Math.max(s.near,z.distanceToPoint(i.origin));n=C(s,e,u.resolution)}if(z.radius+=n,!1!==i.intersectsSphere(z)){if(null===f.boundingBox&&f.computeBoundingBox(),M.copy(f.boundingBox).applyMatrix4(d),a)o=.5*r;else{let e=Math.max(s.near,M.distanceToPoint(i.origin));o=C(s,e,u.resolution)}M.expandByScalar(o),!1!==i.intersectsBox(M)&&(a?function(e,t){let n=e.matrixWorld,o=e.geometry,a=o.attributes.instanceStart,s=o.attributes.instanceEnd,c=Math.min(o.instanceCount,a.count);for(let o=0;o<c;o++){L.start.fromBufferAttribute(a,o),L.end.fromBufferAttribute(s,o),L.applyMatrix4(n);let c=new l.Pq0,d=new l.Pq0;i.distanceSqToSegment(L.start,L.end,d,c),d.distanceTo(c)<.5*r&&t.push({point:d,pointOnLine:c,distance:i.origin.distanceTo(d),object:e,face:null,faceIndex:o,uv:null,[v]:null})}}(this,t):function(e,t,n){let o=t.projectionMatrix,a=e.material.resolution,s=e.matrixWorld,c=e.geometry,d=c.attributes.instanceStart,f=c.attributes.instanceEnd,u=Math.min(c.instanceCount,d.count),p=-t.near;i.at(1,b),b.w=1,b.applyMatrix4(t.matrixWorldInverse),b.applyMatrix4(o),b.multiplyScalar(1/b.w),b.x*=a.x/2,b.y*=a.y/2,b.z=0,E.copy(b),_.multiplyMatrices(t.matrixWorldInverse,s);for(let t=0;t<u;t++){if(S.fromBufferAttribute(d,t),x.fromBufferAttribute(f,t),S.w=1,x.w=1,S.applyMatrix4(_),x.applyMatrix4(_),S.z>p&&x.z>p)continue;if(S.z>p){let e=S.z-x.z,t=(S.z-p)/e;S.lerp(x,t)}else if(x.z>p){let e=x.z-S.z,t=(x.z-p)/e;x.lerp(S,t)}S.applyMatrix4(o),x.applyMatrix4(o),S.multiplyScalar(1/S.w),x.multiplyScalar(1/x.w),S.x*=a.x/2,S.y*=a.y/2,x.x*=a.x/2,x.y*=a.y/2,L.start.copy(S),L.start.z=0,L.end.copy(x),L.end.z=0;let c=L.closestPointToPointParameter(E,!0);L.at(c,A);let u=l.cj9.lerp(S.z,x.z,c),h=u>=-1&&u<=1,m=E.distanceTo(A)<.5*r;if(h&&m){L.start.fromBufferAttribute(d,t),L.end.fromBufferAttribute(f,t),L.start.applyMatrix4(s),L.end.applyMatrix4(s);let r=new l.Pq0,o=new l.Pq0;i.distanceSqToSegment(L.start,L.end,o,r),n.push({point:o,pointOnLine:r,distance:i.origin.distanceTo(o),object:e,face:null,faceIndex:t,uv:null,[v]:null})}}}(this,s,t))}}onBeforeRender(e){let t=this.material.uniforms;t&&t.resolution&&(e.getViewport(y),this.material.uniforms.resolution.value.set(y.z,y.w))}}class O extends u{constructor(){super(),this.isLineGeometry=!0,this.type="LineGeometry"}setPositions(e){let t=e.length-3,n=new Float32Array(2*t);for(let i=0;i<t;i+=3)n[2*i]=e[i],n[2*i+1]=e[i+1],n[2*i+2]=e[i+2],n[2*i+3]=e[i+3],n[2*i+4]=e[i+4],n[2*i+5]=e[i+5];return super.setPositions(n),this}setColors(e,t=3){let n=e.length-t,i=new Float32Array(2*n);if(3===t)for(let r=0;r<n;r+=t)i[2*r]=e[r],i[2*r+1]=e[r+1],i[2*r+2]=e[r+2],i[2*r+3]=e[r+3],i[2*r+4]=e[r+4],i[2*r+5]=e[r+5];else for(let r=0;r<n;r+=t)i[2*r]=e[r],i[2*r+1]=e[r+1],i[2*r+2]=e[r+2],i[2*r+3]=e[r+3],i[2*r+4]=e[r+4],i[2*r+5]=e[r+5],i[2*r+6]=e[r+6],i[2*r+7]=e[r+7];return super.setColors(i,t),this}fromLine(e){let t=e.geometry;return this.setPositions(t.attributes.position.array),this}}class D extends P{constructor(e=new O,t=new m({color:0xffffff*Math.random()})){super(e,t),this.isLine2=!0,this.type="Line2"}}let T=s.forwardRef(function({points:e,color:t=0xffffff,vertexColors:n,linewidth:i,lineWidth:r,segments:o,dashed:d,...f},p){var h,v;let y=(0,c.D)(e=>e.size),g=s.useMemo(()=>o?new P:new D,[o]),[w]=s.useState(()=>new m),S=(null==n||null==(h=n[0])?void 0:h.length)===4?4:3,x=s.useMemo(()=>{let i=o?new u:new O,r=e.map(e=>{let t=Array.isArray(e);return e instanceof l.Pq0||e instanceof l.IUQ?[e.x,e.y,e.z]:e instanceof l.I9Y?[e.x,e.y,0]:t&&3===e.length?[e[0],e[1],e[2]]:t&&2===e.length?[e[0],e[1],0]:e});if(i.setPositions(r.flat()),n){t=0xffffff;let e=n.map(e=>e instanceof l.Q1f?e.toArray():e);i.setColors(e.flat(),S)}return i},[e,o,n,S]);return s.useLayoutEffect(()=>{g.computeLineDistances()},[e,g]),s.useLayoutEffect(()=>{d?w.defines.USE_DASH="":delete w.defines.USE_DASH,w.needsUpdate=!0},[d,w]),s.useEffect(()=>()=>{x.dispose(),w.dispose()},[x]),s.createElement("primitive",(0,a.A)({object:g,ref:p},f),s.createElement("primitive",{object:x,attach:"geometry"}),s.createElement("primitive",(0,a.A)({object:w,attach:"material",color:t,vertexColors:!!n,resolution:[y.width,y.height],linewidth:null!=(v=null!=i?i:r)?v:1,dashed:d,transparent:4===S},f)))}),B=s.forwardRef(({threshold:e=15,geometry:t,...n},i)=>{let r=s.useRef(null);s.useImperativeHandle(i,()=>r.current,[]);let o=s.useMemo(()=>[0,0,0,1,0,0],[]),c=s.useRef(null),d=s.useRef(null);return s.useLayoutEffect(()=>{let n=r.current.parent,i=null!=t?t:null==n?void 0:n.geometry;if(!i||c.current===i&&d.current===e)return;c.current=i,d.current=e;let o=new l.TDQ(i,e).attributes.position.array;r.current.geometry.setPositions(o),r.current.geometry.attributes.instanceStart.needsUpdate=!0,r.current.geometry.attributes.instanceEnd.needsUpdate=!0,r.current.computeLineDistances()}),s.createElement(T,(0,a.A)({segments:!0,points:o,ref:r,raycast:()=>null},n))});var R=n(258),j=n(7605);function k(e){let{scrollSpinRef:t,entranceRef:n,beatSpinRef:i,clickSpinRef:r}=e,a=(0,s.useRef)(null),d=(0,s.useMemo)(()=>{let e=function(){let e=new l.ypk;for(let t=0;t<=216;t++){let n=t/216*Math.PI*2,i=1.468+.012*Math.cos(36*n),r=Math.cos(n)*i,o=Math.sin(n)*i;0===t?e.moveTo(r,o):e.lineTo(r,o)}e.closePath();let t=new l.wAk;t.absarc(0,0,1.16,0,2*Math.PI,!0),e.holes.push(t);let n=new l.QCA(e,{depth:.4,bevelEnabled:!0,bevelThickness:.035,bevelSize:.035,bevelSegments:2,curveSegments:64});return n.center(),n}(),t=new l.Ho_(1.19,1.19,.14,64);return{rimGeo:e,plateGeo:t,rupeeGeo:function(){let e=[],t=new l.ypk;t.moveTo(-.44,.56),t.lineTo(.47,.56),t.lineTo(.42,.41),t.lineTo(-.44,.41),t.closePath(),e.push(t);let n=new l.ypk;n.moveTo(-.44,.27),n.lineTo(.47,.27),n.lineTo(.42,.12),n.lineTo(-.44,.12),n.closePath(),e.push(n);let i=new l.ypk;i.moveTo(-.1,.45),i.lineTo(.05,.45),i.bezierCurveTo(.32,.45,.39,.29,.39,.16),i.bezierCurveTo(.39,-.04,.18,-.16,-.12,-.16),i.lineTo(.38,-.62),i.lineTo(.17,-.62),i.lineTo(-.36,-.13),i.lineTo(-.36,-.01),i.lineTo(-.07,-.01),i.bezierCurveTo(.13,-.01,.23,.06,.23,.18),i.bezierCurveTo(.23,.29,.14,.34,-.1,.34),i.closePath(),e.push(i);let r=new l.QCA(e,{depth:.46,bevelEnabled:!0,bevelThickness:.03,bevelSize:.025,bevelSegments:2,curveSegments:24});if(r.computeBoundingBox(),r.boundingBox){let e=new l.Pq0;r.boundingBox.getCenter(e),r.translate(-e.x,-e.y,-e.z)}return r.scale(1.32,1.32,1),r}(),hatchMaterial:new l.BKk({uniforms:{uLightDir:{value:new l.Pq0(-.6,.85,.9).normalize()}},vertexShader:"\n  varying vec3 vWorldNormal;\n  void main() {\n    vWorldNormal = normalize((modelMatrix * vec4(normal, 0.0)).xyz);\n    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);\n  }\n",fragmentShader:"\n  uniform vec3 uLightDir;\n  varying vec3 vWorldNormal;\n\n  float hatchMask(float coord, float thickness) {\n    float d = abs(fract(coord) - 0.5);\n    float w = max(fwidth(coord), 0.001);\n    return 1.0 - smoothstep(thickness - w, thickness + w, d);\n  }\n\n  void main() {\n    vec3 N = normalize(vWorldNormal);\n    vec3 L = normalize(uLightDir);\n    // Crisp directional ramp biased slightly so lit front faces sit cleanly in > 0.72\n    float NdotL = clamp(dot(N, L) * 0.65 + 0.35, 0.0, 1.0);\n\n    // 45 deg and -45 deg screen-space coordinates for crisp anti-aliased pen hatching\n    vec2 p = gl_FragCoord.xy;\n    float rot45 = (p.x + p.y) * 0.70710678;\n    float rotNeg45 = (p.x - p.y) * 0.70710678;\n\n    vec3 colLit = vec3(0.9608, 0.9882, 0.9216);      // #F5FCEB\n    vec3 colMid = vec3(0.9176, 0.9569, 0.8549);      // #EAF4DA\n    vec3 colShadow = vec3(0.8627, 0.9216, 0.7765);   // #DCEBC6\n    vec3 colDeep = vec3(0.8078, 0.8863, 0.7059);     // #CEE2B4\n\n    vec3 inkMid = vec3(0.2314, 0.2980, 0.1961);      // #3B4C32\n    vec3 inkShadow = vec3(0.1412, 0.2118, 0.1098);   // #24361C\n    vec3 inkDeep = vec3(0.0980, 0.1569, 0.0667);     // #192811\n\n    vec3 finalColor = colLit;\n\n    if (NdotL > 0.72) {\n      finalColor = colLit;\n    } else if (NdotL > 0.42) {\n      float h = hatchMask(rot45 * 0.14, 0.085);\n      finalColor = mix(colMid, inkMid, h * 0.78);\n    } else if (NdotL > 0.18) {\n      float h = hatchMask(rot45 * 0.21, 0.11);\n      finalColor = mix(colShadow, inkShadow, h * 0.88);\n    } else {\n      float h1 = hatchMask(rot45 * 0.22, 0.115);\n      float h2 = hatchMask(rotNeg45 * 0.22, 0.115);\n      float crossH = max(h1, h2);\n      finalColor = mix(colDeep, inkDeep, crossH * 0.92);\n    }\n\n    gl_FragColor = vec4(finalColor, 1.0);\n  }\n"})}},[]);return(0,s.useEffect)(()=>()=>{d.rimGeo.dispose(),d.plateGeo.dispose(),d.rupeeGeo.dispose(),d.hatchMaterial.dispose()},[d]),(0,c.F)((e,o)=>{var s;let c=a.current;if(!c)return;let d=e.clock.getElapsedTime(),f=Math.min(o,.05),u=n.current,p=.045*Math.sin(1.35*d);c.position.y=u.y+p,c.scale.setScalar(u.scale);let h=u.rotY+(null!=(s=null==i?void 0:i.current)?s:0)+r.current+1.07*t.current+l.cj9.clamp(.209*e.pointer.x,-.209,.209),m=.22+l.cj9.clamp(-(.209*e.pointer.y),-.209,.209);c.rotation.y=l.cj9.lerp(c.rotation.y,h,1-Math.exp(-10*f)),c.rotation.x=l.cj9.lerp(c.rotation.x,m,1-Math.exp(-10*f)),c.rotation.z=-.08}),(0,o.jsxs)("group",{ref:a,position:[0,-.9,0],scale:1,rotation:[.22,-1.15,-.08],children:[(0,o.jsx)("mesh",{geometry:d.rimGeo,material:d.hatchMaterial,children:(0,o.jsx)(B,{threshold:22,color:"#192811"})}),(0,o.jsx)("mesh",{geometry:d.plateGeo,material:d.hatchMaterial,rotation:[Math.PI/2,0,0],children:(0,o.jsx)(B,{threshold:22,color:"#192811"})}),(0,o.jsx)("mesh",{geometry:d.rupeeGeo,material:d.hatchMaterial,children:(0,o.jsx)(B,{threshold:22,color:"#192811"})})]})}function H(e){let{scrollSpinRef:t,entranceRef:n,beatSpinRef:i}=e,r=(0,s.useRef)(null),a=(0,s.useRef)(0),[l,c]=(0,s.useState)(!0);(0,s.useEffect)(()=>{let e=r.current;if(!e||!("IntersectionObserver"in window))return;let t=new IntersectionObserver(e=>{let t=e[0];t&&c(t.isIntersecting)},{threshold:.05});return t.observe(e),()=>t.disconnect()},[]);let d=()=>{window.matchMedia("(prefers-reduced-motion: reduce)").matches||j.Ay.to(a,{current:a.current+2*Math.PI,duration:.85,ease:"back.out(1.4)",overwrite:"auto"})};return(0,o.jsx)("div",{ref:r,role:"button",tabIndex:0,"aria-label":"Spin 3D Rupee coin",onClick:d,onKeyDown:e=>{("Enter"===e.key||" "===e.key)&&(e.preventDefault(),d())},title:"Click to spin",className:"w-full h-full cursor-pointer rounded-full focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-forest-deep",children:(0,o.jsx)(R.Hl,{frameloop:l?"always":"never",dpr:[1,2],camera:{position:[0,0,7.2],fov:32},gl:{antialias:!0,alpha:!0,powerPreference:"high-performance"},children:(0,o.jsx)(k,{scrollSpinRef:t,entranceRef:n,beatSpinRef:i,clickSpinRef:a})})})}},8945:(e,t,n)=>{n.d(t,{A:()=>i});function i(){return(i=Object.assign?Object.assign.bind():function(e){for(var t=1;t<arguments.length;t++){var n=arguments[t];for(var i in n)({}).hasOwnProperty.call(n,i)&&(e[i]=n[i])}return e}).apply(null,arguments)}}}]);
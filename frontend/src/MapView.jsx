import {MapContainer,TileLayer,Marker,Popup,useMap} from "react-leaflet";
import L from "leaflet";
import {useEffect} from "react";
const icons={
 energy:new L.DivIcon({className:"pin-wrap",html:'<div class="map-pin pin-energy">⚡</div>',iconSize:[34,42],iconAnchor:[17,38]}),
 hotels:new L.DivIcon({className:"pin-wrap",html:'<div class="map-pin pin-hotel">⌂</div>',iconSize:[34,42],iconAnchor:[17,38]}),
 attractions:new L.DivIcon({className:"pin-wrap",html:'<div class="map-pin pin-attraction">✦</div>',iconSize:[34,42],iconAnchor:[17,38]}),
 food:new L.DivIcon({className:"pin-wrap",html:'<div class="map-pin pin-food">♨</div>',iconSize:[34,42],iconAnchor:[17,38]})
};
function Recenter({center}){const map=useMap();useEffect(()=>{if(center)map.flyTo(center,13,{duration:.8})},[center,map]);return null}
export default function MapView({center,places,onSelect}) {
 return <MapContainer center={center||[31.22,75.77]} zoom={12} scrollWheelZoom className="leaflet-map">
  <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/>
  <Recenter center={center}/>
  {places.map(p=><Marker key={p.id} position={[p.lat,p.lon]} icon={icons[p.group]||icons.attractions} eventHandlers={{click:()=>onSelect(p)}}>
    <Popup><b>{p.name}</b><br/>{p.category||p.group}</Popup>
  </Marker>)}
 </MapContainer>
}
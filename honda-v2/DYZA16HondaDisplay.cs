// SHVDN3 source - Story Mode. Requires SHVDN-compatible C# loader or compilation.
// Calibration is intentionally required; showroom geometry was not collision-tested here.
using System;
using System.IO;
using System.Globalization;
using System.Windows.Forms;
using GTA;
using GTA.Math;
using GTA.Native;

public sealed class DYZA16HondaDisplay : Script
{
    private sealed class Slot
    {
        public string Spawn, Label;
        public int R, G, B;
        public bool Matte, Ready;
        public Vector3 Pos;
        public float Heading;
        public Vehicle Bike;
        public int RequestAt;
    }
    private readonly Slot[] slots = {
        new Slot { Spawn = "sh350", Label = "SH 350i", R=24,G=25,B=28, Matte=true },
        new Slot { Spawn = "ninjalead", Label = "Lead", R=242,G=239,B=230 },
        new Slot { Spawn = "evvario150v1", Label = "Vario 150", R=190,G=15,B=29 }
    };
    private static readonly Vector3 Center = new Vector3(-487.57f,-143.27f,41.68f);
    private readonly string config = Path.Combine("scripts", "DYZA16-HondaDisplay-Positions.txt");
    private bool enabled=true;
    private int nextSlot=0;
    private Blip blip;
    public DYZA16HondaDisplay()
    {
        Interval=350;
        LoadPositions();
        Tick += Update;
        KeyDown += KeysDown;
        Aborted += delegate { RemoveAll(); if(blip!=null && blip.Exists()) blip.Delete(); };
    }
    private void Notify(string text) { GTA.UI.Screen.ShowSubtitle(text, 3500); }
    private void KeysDown(object sender, KeyEventArgs e)
    {
        Ped p=Game.Player.Character;
        if(p==null || !p.Exists() || p.Position.DistanceTo(Center)>35f) return;
        if(e.KeyCode==Keys.F9)
        {
            if(p.IsInVehicle()) { Notify("Honda: exit vehicle before placing display."); return; }
            Slot s=slots[nextSlot];
            // Place at the player's exact selected location; face desired bike direction first.
            Vector3 pos=p.Position;
            foreach(Slot other in slots)
            {
                if(other!=s && other.Ready && other.Pos.DistanceTo(pos)<2.5f)
                { Notify("Honda: leave at least 2.5 m between bikes."); return; }
            }
            Remove(s); s.Pos=pos; s.Heading=p.Heading; s.Ready=true;
            SavePositions();
            string label=s.Label; nextSlot=(nextSlot+1)%slots.Length;
            Notify("Honda: saved "+label+". Next F9: "+slots[nextSlot].Label);
        }
        else if(e.KeyCode==Keys.F10)
        {
            enabled=!enabled; if(!enabled) RemoveAll();
            Notify(enabled?"Honda display ON":"Honda display OFF");
        }
        else if(e.KeyCode==Keys.F11)
        {
            nextSlot=(nextSlot+1)%slots.Length;
            Notify("Honda: F9 selects location for "+slots[nextSlot].Label);
        }
    }
    private void Update(object sender, EventArgs e)
    {
        Ped player=Game.Player.Character;
        if(player==null || !player.Exists()) return;
        if(blip==null || !blip.Exists())
        {
            blip=World.CreateBlip(Center); blip.Sprite=(BlipSprite)226; blip.Name="Honda HEAD";
            Function.Call(Hash.SET_BLIP_AS_SHORT_RANGE,blip.Handle,true);
        }
        float dist=player.Position.DistanceTo(Center);
        if(!enabled || dist>80f) { RemoveAll(); return; }
        if(dist>45f) return;
        foreach(Slot s in slots)
        {
            if(!s.Ready || (s.Bike!=null && s.Bike.Exists())) continue;
            // Don't create while the player occupies the selected display spot.
            if(player.Position.DistanceTo(s.Pos)<1.6f) continue;
            int hash=Game.GenerateHash(s.Spawn);
            Model m=new Model(hash);
            if(!m.IsValid || !m.IsVehicle) continue;
            if(!m.IsLoaded)
            {
                if(s.RequestAt==0) s.RequestAt=Game.GameTime;
                if(Game.GameTime-s.RequestAt<6000) Function.Call(Hash.REQUEST_MODEL,hash);
                else { Function.Call(Hash.SET_MODEL_AS_NO_LONGER_NEEDED,hash); s.RequestAt=0; }
                continue;
            }
            s.RequestAt=0;
            // Avoid spawning if another vehicle is already at this location.
            if(Function.Call<bool>(Hash.IS_ANY_VEHICLE_NEAR_POINT,s.Pos.X,s.Pos.Y,s.Pos.Z,1.25f)) continue;
            Vehicle v=World.CreateVehicle(m,s.Pos,s.Heading);
            m.MarkAsNoLongerNeeded();
            if(v==null || !v.Exists()) continue;
            s.Bike=v; v.IsPersistent=true;
            Function.Call(Hash.SET_VEHICLE_ON_GROUND_PROPERLY,v.Handle,5f);
            Function.Call(Hash.SET_VEHICLE_MOD_KIT,v.Handle,0);
            Function.Call(Hash.SET_VEHICLE_MOD_COLOR_1,v.Handle,s.Matte?3:1,0,0);
            Function.Call(Hash.SET_VEHICLE_CUSTOM_PRIMARY_COLOUR,v.Handle,s.R,s.G,s.B);
            Function.Call(Hash.SET_VEHICLE_CUSTOM_SECONDARY_COLOUR,v.Handle,20,20,23);
            Function.Call(Hash.SET_VEHICLE_ENGINE_ON,v.Handle,false,true,true);
            Function.Call(Hash.SET_VEHICLE_DOORS_LOCKED,v.Handle,2);
            Function.Call(Hash.SET_ENTITY_INVINCIBLE,v.Handle,true);
            Function.Call(Hash.FREEZE_ENTITY_POSITION,v.Handle,true);
        }
    }
    private void Remove(Slot s)
    {
        if(s.Bike!=null && s.Bike.Exists()) s.Bike.Delete(); s.Bike=null;
        if(s.RequestAt!=0) { Function.Call(Hash.SET_MODEL_AS_NO_LONGER_NEEDED,Game.GenerateHash(s.Spawn)); s.RequestAt=0; }
    }
    private void RemoveAll() { foreach(Slot s in slots) Remove(s); }
    private void SavePositions()
    {
        try {
            Directory.CreateDirectory(Path.GetDirectoryName(config));
            using(StreamWriter w=new StreamWriter(config)) foreach(Slot s in slots) if(s.Ready)
                w.WriteLine(string.Format(CultureInfo.InvariantCulture,"{0}|{1:R}|{2:R}|{3:R}|{4:R}",s.Spawn,s.Pos.X,s.Pos.Y,s.Pos.Z,s.Heading));
        } catch(Exception) { Notify("Honda: position saved for this session only (file write failed)."); }
    }
    private void LoadPositions()
    {
        try {
            if(!File.Exists(config)) return;
            foreach(string line in File.ReadAllLines(config)) {
                string[] p=line.Split('|'); if(p.Length!=5) continue;
                float x,y,z,h;
                if(!float.TryParse(p[1],NumberStyles.Float,CultureInfo.InvariantCulture,out x)||!float.TryParse(p[2],NumberStyles.Float,CultureInfo.InvariantCulture,out y)||!float.TryParse(p[3],NumberStyles.Float,CultureInfo.InvariantCulture,out z)||!float.TryParse(p[4],NumberStyles.Float,CultureInfo.InvariantCulture,out h)) continue;
                Vector3 loc=new Vector3(x,y,z); if(float.IsNaN(x)||float.IsNaN(y)||float.IsNaN(z)||float.IsNaN(h)||float.IsInfinity(h)||loc.DistanceTo(Center)>35f) continue;
                foreach(Slot s in slots) if(s.Spawn==p[0]) { s.Pos=loc; s.Heading=h; s.Ready=true; }
            }
        } catch(Exception) { }
    }
}

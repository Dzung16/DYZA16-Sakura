using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using GTA;
using GTA.Math;
using GTA.Native;

public sealed class BaDinhSurvey : Script {
    const float X=-1200f, Y=-35f;
    const double Angle=140.5*Math.PI/180.0;
    readonly List<Vector3> points=new List<Vector3>();
    readonly List<string> rows=new List<string>();
    readonly string path=Path.Combine("scripts","DYZA16-BaDinh-V07-Terrain.csv");
    int index, attempts, next; bool requested, active, done;
    public BaDinhSurvey() {
        Interval=100;
        // Square + main building + side terraces + shortened rear tree corridor.
        AddRect(-183.5f,183.5f,-152,-15,12);
        AddRect(-91,91,-22,12,12);
        AddRect(-23,23,-30,30,8);
        AddRect(-100,100,3,11,10);
        rows.Add("x,y,ground_z,ground_ok,water_z,water_ok");
        Tick+=Run; Aborted+=(s,e)=>Flush();
    }
    void AddRect(float x0,float x1,float y0,float y1,float step) {
        int nx=(int)Math.Ceiling((x1-x0)/step), ny=(int)Math.Ceiling((y1-y0)/step);
        for(int i=0;i<=nx;i++)for(int j=0;j<=ny;j++){
            double u=x0+(x1-x0)*i/nx,v=y0+(y1-y0)*j/ny;
            var p=new Vector3((float)(X+u*Math.Cos(Angle)-v*Math.Sin(Angle)),(float)(Y+u*Math.Sin(Angle)+v*Math.Cos(Angle)),120);
            if(!points.Exists(q=>Math.Abs(q.X-p.X)<.05f&&Math.Abs(q.Y-p.Y)<.05f))points.Add(p);
        }
    }
    static string N(float f){return f.ToString("0.000",CultureInfo.InvariantCulture);}
    void Flush(){
        if(!active)return;
        Directory.CreateDirectory("scripts");
        File.WriteAllLines(path,rows.ToArray(),Encoding.UTF8);
    }
    void Run(object sender,EventArgs e){
        if(done || Game.GameTime<next)return;
        var ped=Game.Player.Character;
        if(ped==null || !ped.Exists())return;
        Vector3 here=ped.Position;
        if(!active){
            if(Math.Abs(here.X+1162)>110 || Math.Abs(here.Y-11)>110)return;
            // No teleport, terrain edits, hiding, or collision changes.
            active=true;Flush();
            GTA.UI.Notification.Show("Ba Dinh V07: terrain survey started.");
        }
        if(index>=points.Count){Flush();done=true;GTA.UI.Notification.Show("Ba Dinh: survey complete. CSV in scripts.");return;}
        Vector3 p=points[index];
        if(Math.Abs(here.X-p.X)>300 || Math.Abs(here.Y-p.Y)>300)return;
        if(!requested){
            Function.Call(Hash.REQUEST_COLLISION_AT_COORD,p.X,p.Y,55f);
            requested=true;next=Game.GameTime+200;return;
        }
        float z=0,w=0;bool ground=false,water=false;
        using(var o=new OutputArgument()){
            ground=Function.Call<bool>(Hash.GET_GROUND_Z_FOR_3D_COORD,p.X,p.Y,p.Z,o,false,false);
            if(ground)z=o.GetResult<float>();
        }
        if(!ground && ++attempts<4){requested=false;return;}
        using(var o=new OutputArgument()){
            water=Function.Call<bool>(Hash.GET_WATER_HEIGHT_NO_WAVES,p.X,p.Y,p.Z,o);
            if(water)w=o.GetResult<float>();
        }
        rows.Add(N(p.X)+","+N(p.Y)+","+(ground?N(z):"")+","+(ground?"1":"0")+","+(water?N(w):"")+","+(water?"1":"0"));
        index++;attempts=0;requested=false;
        if(index%20==0 || index==points.Count)Flush();
    }
}

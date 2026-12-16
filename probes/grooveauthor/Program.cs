using System;
using System.IO;
using Path = System.IO.Path;
using System.Linq;
using System.Text.Json;
using System.Threading;
using System.Security.Cryptography;
using Fumen;
using Fumen.ChartDefinition;
using System.Collections.Generic;
using StepManiaLibrary.PerformedChart;
using StepManiaLibrary.ExpressedChart;
using Fumen.Converters;
using static Fumen.Converters.SMCommon;
using StepManiaLibrary;

class Probe {
// Synthetic configuration, informed by public GrooveAuthor v1.1.4 defaults.
// No artist-specific production presets, chart rows, or private adapter code.
 static object Generate(StepGraph graph, Chart chart, int seed, int subdivision, int count) {
  var pattern=new PatternConfig {
   BeatSubDivision=subdivision, StartingFootChoice=PatternConfigStartingFootChoice.Automatic,
   LeftFootStartChoice=PatternConfigStartFootChoice.AutomaticSameOrNewLane,
   RightFootStartChoice=PatternConfigStartFootChoice.AutomaticSameOrNewLane,
   LeftFootEndChoice=PatternConfigEndFootChoice.AutomaticIgnoreFollowingSteps,
   RightFootEndChoice=PatternConfigEndFootChoice.AutomaticIgnoreFollowingSteps,
   SameArrowStepWeight=25,NewArrowStepWeight=75,StepTypeCheckPeriod=16,
   LimitSameArrowsInARowPerFoot=true,MaxSameArrowsInARowPerFoot=3
  };
  var performed=new StepManiaLibrary.PerformedChart.Config();
  performed.ArrowWeights=new Dictionary<string,List<int>> {{"dance-single",new List<int>{1,1,1,1}}};
  performed.Facing.MaxInwardPercentage=1;performed.Facing.InwardPercentageCutoff=.34;
  performed.Facing.MaxOutwardPercentage=1;performed.Facing.OutwardPercentageCutoff=.34;
  var st=performed.StepTightening;
  st.SpeedTighteningEnabled=false;st.SpeedMinTimeSeconds=120.0/(4*170);st.SpeedMaxTimeSeconds=120.0/(4*125);
  st.SpeedTighteningMinDistance=0;st.DistanceTighteningEnabled=false;st.DistanceMin=1.4;st.DistanceMax=2.333333;
  st.StretchTighteningEnabled=false;st.StretchDistanceMin=2.333333;st.StretchDistanceMax=3.333333;
  st.LateralMinPanelDistance=.166667;st.LongitudinalMinPanelDistance=-.125;
  performed.LateralTightening.Enabled=false;performed.LateralTightening.RelativeNPS=1.65;performed.LateralTightening.AbsoluteNPS=12;performed.LateralTightening.Speed=3;
  performed.Transitions.Enabled=false;performed.Transitions.StepsPerTransitionMin=0;performed.Transitions.StepsPerTransitionMax=1024;
  performed.Transitions.MinimumPadWidth=5;performed.Transitions.TransitionCutoffPercentage=.5;
  pattern.Init();performed.Init();
  if(!pattern.Validate("synthetic")||!performed.Validate("synthetic"))throw new Exception("Synthetic config invalid");
  var timing=chart.Layers[0].Events.Where(e=>e is not LaneNote).ToList();
  var initial=Enumerable.Range(0,Constants.NumFeet).Select(f=>graph.GetRoot().State[f,Constants.DefaultFootPortion].Arrow).ToArray();
  int first=192, spacing=48/subdivision,last=first+(count-1)*spacing;
  var pc=PerformedChart.CreateWithPattern(graph,pattern,performed,first,last,seed,Constants.InvalidFoot,new double[2],initial,new[]{Constants.InvalidArrowIndex,Constants.InvalidArrowIndex},new int[4],new int[2],timing,0,0,null,2*subdivision,"synthetic");
  if(pc==null)throw new Exception("Native pattern generation failed");
  var ev=pc.CreateSMChartEvents();
  var taps=ev.OfType<LaneTapNote>().OrderBy(n=>n.IntegerPosition).ThenBy(n=>n.Lane).ToArray();
  if(ev.OfType<LaneNote>().Count()!=count || taps.Length!=count || taps.Where((n,i)=>n.IntegerPosition!=first+i*spacing || n.Lane<0 || n.Lane>3 || n.SourceType!="1").Any())throw new Exception("Unexpected native output");
  var all=timing.Concat(ev).OrderBy(e=>e,new SMEventComparer()).ToList();
  var ecc=new StepManiaLibrary.ExpressedChart.Config();
  ecc.BracketParsingDetermination=BracketParsingDetermination.UseDefaultMethod;
  ecc.DefaultBracketParsingMethod=BracketParsingMethod.NoBrackets;
  ecc.Init();
  var expressed=ExpressedChart.CreateFromSMEvents(all,graph,ecc,8);
  if(expressed==null)throw new Exception("Independent expressed footing failed");
  var stepTypes=new SortedDictionary<string,int>();int alternating=0,same=0,other=0,previous=-1;
  foreach(var e in expressed.StepEvents) {
   if(e.LinkInstance.GraphLink.IsSingleStep(out var type,out var foot)){
    string k=type.ToString();stepTypes[k]=stepTypes.GetValueOrDefault(k)+1;
    if(previous>=0){if(previous==foot)same++;else alternating++;}previous=foot;
   }else other++;
  }
  return new {seed,subdivision,count,first,last,notes=taps.Select(n=>new[]{n.IntegerPosition,n.Lane}).ToArray(),footing=new{alternating,same,other,stepTypes}};
 }

 static int Main(string[] args) {
  if(args.Length!=2) return 2;
  var resources=args[0]; var output=args[1];
  Directory.CreateDirectory(output);
  Logger.StartUp(new Logger.Config { Level = LogLevel.Error, WriteToConsole = true });
  var pad=PadData.LoadPadData("dance-single",Path.Combine(resources,"dance-single.json")).Result;
  var graph=StepGraph.Load(Path.Combine(resources,"dance-single.fsg"),pad);
  if(pad==null || graph==null) throw new Exception("Pad or graph load failed");
  var fixture=Path.Combine(output,"synthetic.sm");
  File.WriteAllText(fixture,"#TITLE:Synthetic runtime fixture;\n#ARTIST:Fixture;\n#OFFSET:0;\n#BPMS:0=120;\n#NOTES:\n dance-single:\n fixture:\n Easy:\n 8:\n 0,0,0,0,0:\n1000\n0001\n0100\n0010\n,\n1000\n0001\n0100\n0010\n;\n");
  var song=Reader.CreateReader(new FileInfo(fixture)).LoadAsync(CancellationToken.None).Result;
  var charts=song.Charts.Where(c=>c.Type=="dance-single").ToArray();
  if(charts.Length!=1 || charts[0].DifficultyRating!=8) throw new Exception("Synthetic chart parse mismatch");
  var patterns=new[]{Generate(graph,charts[0],101,1,16),Generate(graph,charts[0],102,2,24),Generate(graph,charts[0],103,2,32),Generate(graph,charts[0],104,4,48),Generate(graph,charts[0],105,4,64)};
  var result=new {patterns,scope="synthetic GrooveAuthor native pattern generation and expressed footing",charts=charts.Length,meter=charts[0].DifficultyRating,events=charts[0].Layers[0].Events.Count, pad_loaded=true,graph_loaded=true,engine=typeof(StepGraph).Assembly.FullName, runtime=System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription,platform=System.Runtime.InteropServices.RuntimeInformation.OSDescription};
  File.WriteAllText(Path.Combine(output,"result.json"),JsonSerializer.Serialize(result));
  Console.WriteLine(JsonSerializer.Serialize(result));return 0;
 }
}

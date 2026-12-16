using System;
using System.IO;
using Path = System.IO.Path;
using System.Linq;
using System.Text.Json;
using System.Threading;
using System.Security.Cryptography;
using Fumen;
using Fumen.Converters;
using StepManiaLibrary;

class Probe {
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
  var result=new {scope="synthetic GrooveAuthor assembly, pad, step graph and Fumen parse only",charts=charts.Length,meter=charts[0].DifficultyRating,events=charts[0].Layers[0].Events.Count, pad_loaded=true,graph_loaded=true,engine=typeof(StepGraph).Assembly.FullName, runtime=System.Runtime.InteropServices.RuntimeInformation.FrameworkDescription,platform=System.Runtime.InteropServices.RuntimeInformation.OSDescription};
  File.WriteAllText(Path.Combine(output,"result.json"),JsonSerializer.Serialize(result));
  Console.WriteLine(JsonSerializer.Serialize(result));return 0;
 }
}

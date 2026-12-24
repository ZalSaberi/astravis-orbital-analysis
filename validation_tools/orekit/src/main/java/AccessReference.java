import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import org.hipparchus.ode.events.Action;
import org.orekit.bodies.GeodeticPoint;
import org.orekit.bodies.OneAxisEllipsoid;
import org.orekit.data.DataContext;
import org.orekit.data.DirectoryCrawler;
import org.orekit.frames.FramesFactory;
import org.orekit.frames.TopocentricFrame;
import org.orekit.propagation.analytical.tle.TLE;
import org.orekit.propagation.analytical.tle.TLEPropagator;
import org.orekit.propagation.events.ElevationDetector;
import org.orekit.time.AbsoluteDate;
import org.orekit.time.TimeScale;
import org.orekit.time.TimeScalesFactory;
import org.orekit.utils.Constants;
import org.orekit.utils.IERSConventions;

/** Standalone reference adapter. No ASTRAVIS/Skyfield calculations used. */
public class AccessReference {
    record Event(AbsoluteDate date, boolean rising) {}
    static String stamp(AbsoluteDate d, TimeScale utc) {
        return d.toStringWithoutUtcOffset(utc, 6) + "Z";
    }
    static double elevation(TLEPropagator prop, TopocentricFrame topo, AbsoluteDate date) {
        var frame = prop.getFrame();
        return Math.toDegrees(topo.getElevation(prop.getPVCoordinates(date, frame).getPosition(), frame, date));
    }
    // Coarse grid followed by bounded local refinement around the best grid point.
    static double peak(TLEPropagator prop, TopocentricFrame topo, AbsoluteDate a, AbsoluteDate b) {
        double duration = b.durationFrom(a);
        int n = Math.max(1, (int)Math.ceil(duration / 5.0));
        double step = duration / n, best = -90.0;
        int index = 0;
        for (int i = 0; i <= n; i++) {
            double e = elevation(prop, topo, a.shiftedBy(i * step));
            if (e > best) { best = e; index = i; }
        }
        double lo = Math.max(0, (index-1)*step), hi = Math.min(duration, (index+1)*step);
        for (int i = 0; i < 32; i++) {
            double x = lo+(hi-lo)/3, y = hi-(hi-lo)/3;
            double ex = elevation(prop,topo,a.shiftedBy(x)), ey = elevation(prop,topo,a.shiftedBy(y));
            best = Math.max(best, Math.max(ex, ey));
            if (ex < ey) lo = x; else hi = y;
        }
        return best;
    }
    static void append(List<String> windows, List<String> peaks, String id, AbsoluteDate a, AbsoluteDate b,
                       TimeScale utc, TLEPropagator prop, TopocentricFrame topo) {
        String row = id+","+stamp(a,utc)+","+stamp(b,utc);
        windows.add(row);
        peaks.add(row+","+Double.toString(peak(prop,topo,a,b)));
    }
    public static void main(String[] args) throws Exception {
        if (args.length != 3) throw new IllegalArgumentException("Usage: cases.tsv orekit-data output.csv");
        Path data = Path.of(args[1]);
        if (!Files.isDirectory(data)) throw new IllegalArgumentException("Missing Orekit data directory: " + data);
        DataContext.getDefault().getDataProvidersManager().addProvider(new DirectoryCrawler(data.toFile()));
        TimeScale utc = TimeScalesFactory.getUTC();
        OneAxisEllipsoid earth = new OneAxisEllipsoid(Constants.WGS84_EARTH_EQUATORIAL_RADIUS,
            Constants.WGS84_EARTH_FLATTENING, FramesFactory.getITRF(IERSConventions.IERS_2010, true));
        List<String> input = Files.readAllLines(Path.of(args[0]), StandardCharsets.UTF_8);
        if (input.isEmpty() || !input.get(0).equals("case_id\tline1\tline2\tstart_utc\tend_utc\tlat_deg\tlon_deg\theight_m\tmask_deg"))
            throw new IllegalArgumentException("Invalid input header");
        List<String> output = new ArrayList<>();
        output.add("case_id,start_utc,end_utc");
        List<String> peaks = new ArrayList<>();
        peaks.add("case_id,start_utc,end_utc,peak_elevation_deg");
        for (String line : input.subList(1, input.size())) {
            String[] x = line.split("\t", -1);
            if (x.length != 9 || !x[0].matches("[0-9]{5}-M[0-9]{2,}")) throw new IllegalArgumentException("Invalid case row");
            AbsoluteDate start = new AbsoluteDate(x[3], utc), end = new AbsoluteDate(x[4], utc);
            var prop = TLEPropagator.selectExtrapolator(new TLE(x[1], x[2]));
            var point = new GeodeticPoint(Math.toRadians(Double.parseDouble(x[5])), Math.toRadians(Double.parseDouble(x[6])), Double.parseDouble(x[7]));
            var topo = new TopocentricFrame(earth, point, "station");
            List<Event> events = new ArrayList<>();
            var detector = new ElevationDetector(10.0, 0.001, topo)
                .withConstantElevation(Math.toRadians(Double.parseDouble(x[8])))
                .withHandler((s, d, rising) -> { events.add(new Event(s.getDate(), rising)); return Action.CONTINUE; });
            AbsoluteDate active = detector.g(prop.propagate(start)) >= 0 ? start : null;
            prop.addEventDetector(detector);
            prop.propagate(start, end);
            prop.clearEventsDetectors();
            int before = output.size();
            for (Event event : events) {
                AbsoluteDate t = event.date();
                if (t.compareTo(start) < 0 || t.compareTo(end) > 0) throw new IllegalStateException("Event outside interval: " + x[0]);
                if (event.rising()) {
                    if (active != null && !t.equals(start)) throw new IllegalStateException("Repeated rise: " + x[0]);
                    active = t;
                } else {
                    if (active == null && !t.equals(start)) throw new IllegalStateException("Unexpected set: " + x[0]);
                    if (active != null && t.compareTo(active) > 0) append(output,peaks,x[0],active,t,utc,prop,topo);
                    active = null;
                }
            }
            if (active != null && end.compareTo(active)>0) append(output,peaks,x[0],active,end,utc,prop,topo);
            if (output.size()==before) output.add(x[0]+",,");
            System.out.println("Completed " + x[0]);
        }
        if (!args[2].endsWith(".csv")) throw new IllegalArgumentException("Output must end in .csv");
        Files.write(Path.of(args[2]),output,StandardCharsets.UTF_8);
        Files.write(Path.of(args[2].substring(0,args[2].length()-4)+".peaks.csv"),peaks,StandardCharsets.UTF_8);
        System.out.println("Reference CSV written: " + args[2]);
    }
}

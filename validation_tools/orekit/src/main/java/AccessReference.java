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
        for (String line : input.subList(1, input.size())) {
            String[] x = line.split("\t", -1);
            if (x.length != 9 || !x[0].matches("[0-9]{5}-M[0-9]{2,}")) throw new IllegalArgumentException("Invalid case row");
            AbsoluteDate start = new AbsoluteDate(x[3], utc), end = new AbsoluteDate(x[4], utc);
            var prop = TLEPropagator.selectExtrapolator(new TLE(x[1], x[2]));
            var point = new GeodeticPoint(Math.toRadians(Double.parseDouble(x[5])), Math.toRadians(Double.parseDouble(x[6])), Double.parseDouble(x[7]));
            var topo = new TopocentricFrame(earth, point, "station");
            List<Event> events = new ArrayList<>();
            var detector = new ElevationDetector(30.0, 0.001, topo)
                .withConstantElevation(Math.toRadians(Double.parseDouble(x[8])))
                .withHandler((s, d, rising) -> { events.add(new Event(s.getDate(), rising)); return Action.CONTINUE; });
            AbsoluteDate active = detector.g(prop.propagate(start)) >= 0 ? start : null;
            prop.addEventDetector(detector);
            prop.propagate(start, end);
            int before = output.size();
            for (Event event : events) {
                AbsoluteDate t = event.date();
                if (t.compareTo(start) < 0 || t.compareTo(end) > 0) throw new IllegalStateException("Event outside interval: " + x[0]);
                if (event.rising()) {
                    if (active != null && !t.equals(start)) throw new IllegalStateException("Repeated rise: " + x[0]);
                    active = t;
                } else {
                    if (active == null && !t.equals(start)) throw new IllegalStateException("Unexpected set: " + x[0]);
                    if (active != null && t.compareTo(active) > 0) output.add(x[0]+","+stamp(active,utc)+","+stamp(t,utc));
                    active = null;
                }
            }
            if (active != null && end.compareTo(active)>0) output.add(x[0]+","+stamp(active,utc)+","+stamp(end,utc));
            if (output.size()==before) output.add(x[0]+",,");
            System.out.println("Completed " + x[0]);
        }
        Files.write(Path.of(args[2]),output,StandardCharsets.UTF_8);
        System.out.println("Reference CSV written: " + args[2]);
    }
}

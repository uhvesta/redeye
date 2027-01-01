import java.lang.classfile.*;
import java.lang.classfile.attribute.*;
import java.lang.classfile.constantpool.Utf8Entry;
import java.lang.classfile.instruction.*;
import java.net.*;
import java.nio.file.*;
import java.util.*;
import java.util.function.Consumer;
import java.util.jar.JarEntry;
import java.util.jar.JarFile;

/**
 * Checks redeye output against javac output on a real JVM.
 *   java ClassParity.java REDEYE_JAR JAVAC_JAR_OR_DIR CLASSPATH
 * Prints one line per deviation, `KIND class member detail`, then a `SUMMARY` line:
 *   VERIFY  java.lang.classfile verifier error (every failing method)
 *   LINK    HotSpot refuses to link the class (VerifyError, ClassFormatError, ...)
 *   MISSING/EXTRA   class, method or field that only one compiler emits
 *   CLASS/ATTR      class version, access flags, signature, exceptions, constants, annotations, nesting, module differ
 * and, not observable through the language or core reflection (SOFT):
 *   INNERREF  InnerClasses entries for types that this class only mentions
 *   SYNTH     names, descriptors and flags of compiler-private members (lambda$..., access$..., $SwitchMap$...)
 * `code=a/b` and `lines=a/b` count the methods present in both whose instructions / line number tables are the same.
 */
public final class ClassParity {
    static final Set<String> SOFT = Set.of("INNERREF", "SYNTH");

    /** Classes from memory first, then from the class path, then from the platform. */
    static final class Loader extends URLClassLoader {
        final Map<String, byte[]> classes;
        Loader(Map<String, byte[]> classes, URL[] u) { super(u, ClassLoader.getPlatformClassLoader()); this.classes = classes; }
        @Override protected Class<?> findClass(String n) throws ClassNotFoundException {
            byte[] b = classes.get(n.replace('.', '/') + ".class");
            return b == null ? super.findClass(n) : defineClass(n, b, 0, b.length);
        }
        void link(String n) throws ClassNotFoundException { resolveClass(loadClass(n)); }
    }

    static Map<String, byte[]> read(Path p) throws Exception {
        Map<String, byte[]> m = new TreeMap<>();
        if (Files.isDirectory(p)) {
            try (var s = Files.walk(p)) {
                for (Path f : (Iterable<Path>) s::iterator)
                    if (f.toString().endsWith(".class")) m.put(p.relativize(f).toString(), Files.readAllBytes(f));
            }
        } else try (JarFile j = new JarFile(p.toFile())) {
            for (JarEntry e : Collections.list(j.entries()))
                if (e.getName().endsWith(".class")) m.put(e.getName(), j.getInputStream(e).readAllBytes());
        }
        return m;
    }

    static boolean priv(String n) { return n.startsWith("lambda$") || n.startsWith("access$") || n.startsWith("$SwitchMap$") || n.equals("$deserializeLambda$"); }

    // ---- attribute rendering: explicit, never a default toString that could print an identity hash

    static String value(AnnotationValue v) {
        return switch (v) {
            case AnnotationValue.OfConstant c -> c.tag() + ":" + c.resolvedValue();
            case AnnotationValue.OfEnum e -> "e:" + e.className().stringValue() + "." + e.constantName().stringValue();
            case AnnotationValue.OfClass c -> "c:" + c.className().stringValue();
            case AnnotationValue.OfAnnotation a -> annotation(a.annotation());
            case AnnotationValue.OfArray a -> a.values().stream().map(ClassParity::value).toList().toString();
        };
    }
    static String annotation(Annotation a) {
        var sb = new StringBuilder("@").append(a.className().stringValue()).append('(');
        for (var e : a.elements()) sb.append(e.name().stringValue()).append('=').append(value(e.value())).append(';');
        return sb.append(')').toString();
    }
    static String annotations(List<Annotation> l) { return l.stream().map(ClassParity::annotation).toList().toString(); }
    static String typeAnnotations(List<TypeAnnotation> l) {
        return l.stream().map(t -> t.targetInfo().targetType() + target(t.targetInfo())
            + t.targetPath().stream().map(p -> p.typePathKind() + "" + p.typeArgumentIndex()).toList()
            + annotation(t.annotation())).sorted().toList().toString();
    }
    static String target(TypeAnnotation.TargetInfo i) {
        return switch (i) {
            case TypeAnnotation.TypeParameterTarget t -> "#" + t.typeParameterIndex();
            case TypeAnnotation.SupertypeTarget t -> "#" + t.supertypeIndex();
            case TypeAnnotation.TypeParameterBoundTarget t -> "#" + t.typeParameterIndex() + "." + t.boundIndex();
            case TypeAnnotation.FormalParameterTarget t -> "#" + t.formalParameterIndex();
            case TypeAnnotation.ThrowsTarget t -> "#" + t.throwsTargetIndex();
            case TypeAnnotation.CatchTarget t -> "#" + t.exceptionTableIndex();
            case TypeAnnotation.TypeArgumentTarget t -> "#" + t.typeArgumentIndex();
            default -> "";
        };
    }
    static String module(ModuleAttribute m) {
        var l = new TreeSet<String>();
        for (var r : m.requires()) l.add("requires " + r.requiresFlagsMask() + " " + r.requires().name().stringValue() + r.requiresVersion().map(v -> "@" + v.stringValue()).orElse(""));
        for (var x : m.exports()) l.add("exports " + x.exportsFlagsMask() + " " + x.exportedPackage().asSymbol().name() + x.exportsTo().stream().map(t -> t.name().stringValue()).toList());
        for (var x : m.opens()) l.add("opens " + x.opensFlagsMask() + " " + x.openedPackage().asSymbol().name() + x.opensTo().stream().map(t -> t.name().stringValue()).toList());
        for (var u : m.uses()) l.add("uses " + u.asInternalName());
        for (var p : m.provides()) l.add("provides " + p.provides().asInternalName() + p.providesWith().stream().map(t -> t.asInternalName()).toList());
        return m.moduleFlagsMask() + " " + m.moduleName().name().stringValue() + l;
    }
    static String inner(InnerClassInfo i) {
        return i.innerClass().asInternalName() + "/" + i.outerClass().map(x -> x.asInternalName()).orElse("-") + "/" + i.innerName().map(Utf8Entry::stringValue).orElse("-") + "/" + Integer.toHexString(i.flagsMask());
    }

    static String attrs(AttributedElement e) {
        var sb = new StringBuilder();
        e.findAttribute(Attributes.signature()).ifPresent(a -> sb.append(" sig=").append(a.signature().stringValue()));
        e.findAttribute(Attributes.exceptions()).ifPresent(a -> sb.append(" throws=").append(a.exceptions().stream().map(x -> x.asInternalName()).toList()));
        e.findAttribute(Attributes.constantValue()).ifPresent(a -> { Object v = a.constant().constantValue(); sb.append(" const=").append(v.getClass().getSimpleName()).append(':').append(v); });
        if (e.findAttribute(Attributes.deprecated()).isPresent()) sb.append(" deprecated");
        if (e.findAttribute(Attributes.synthetic()).isPresent()) sb.append(" synthetic");
        e.findAttribute(Attributes.annotationDefault()).ifPresent(a -> sb.append(" default=").append(value(a.defaultValue())));
        e.findAttribute(Attributes.methodParameters()).ifPresent(a -> sb.append(" params=").append(a.parameters().stream().map(p -> p.name().map(Utf8Entry::stringValue).orElse("-") + ":" + Integer.toHexString(p.flagsMask())).toList()));
        e.findAttribute(Attributes.runtimeVisibleAnnotations()).ifPresent(a -> sb.append(" rva=").append(annotations(a.annotations())));
        e.findAttribute(Attributes.runtimeInvisibleAnnotations()).ifPresent(a -> sb.append(" ria=").append(annotations(a.annotations())));
        e.findAttribute(Attributes.runtimeVisibleParameterAnnotations()).ifPresent(a -> sb.append(" rvpa=").append(a.parameterAnnotations().stream().map(ClassParity::annotations).toList()));
        e.findAttribute(Attributes.runtimeInvisibleParameterAnnotations()).ifPresent(a -> sb.append(" ripa=").append(a.parameterAnnotations().stream().map(ClassParity::annotations).toList()));
        e.findAttribute(Attributes.runtimeVisibleTypeAnnotations()).ifPresent(a -> sb.append(" rvta=").append(typeAnnotations(a.annotations())));
        e.findAttribute(Attributes.runtimeInvisibleTypeAnnotations()).ifPresent(a -> sb.append(" rita=").append(typeAnnotations(a.annotations())));
        e.findAttribute(Attributes.enclosingMethod()).ifPresent(a -> sb.append(" encl=").append(a.enclosingClass().asInternalName()).append(a.enclosingMethodName().map(x -> "." + x.stringValue()).orElse("")).append(a.enclosingMethodType().map(Utf8Entry::stringValue).orElse("")));
        e.findAttribute(Attributes.nestHost()).ifPresent(a -> sb.append(" host=").append(a.nestHost().asInternalName()));
        e.findAttribute(Attributes.nestMembers()).ifPresent(a -> sb.append(" members=").append(new TreeSet<>(a.nestMembers().stream().map(x -> x.asInternalName()).toList())));
        e.findAttribute(Attributes.permittedSubclasses()).ifPresent(a -> sb.append(" permits=").append(a.permittedSubclasses().stream().map(x -> x.asInternalName()).toList()));
        e.findAttribute(Attributes.record()).ifPresent(a -> sb.append(" record=").append(a.components().stream().map(x -> x.name().stringValue() + ":" + x.descriptor().stringValue() + attrs(x)).toList()));
        e.findAttribute(Attributes.sourceFile()).ifPresent(a -> sb.append(" source=").append(a.sourceFile().stringValue()));
        e.findAttribute(Attributes.module()).ifPresent(a -> sb.append(" module=").append(module(a)));
        e.findAttribute(Attributes.modulePackages()).ifPresent(a -> sb.append(" packages=").append(new TreeSet<>(a.packages().stream().map(p -> p.asSymbol().name()).toList())));
        e.findAttribute(Attributes.moduleMainClass()).ifPresent(a -> sb.append(" mainClass=").append(a.mainClass().asInternalName()));
        return sb.toString();
    }
    /** InnerClasses entries that are about this class or its direct members (own) or about others. */
    static TreeSet<String> inners(ClassModel c, boolean own) {
        String self = c.thisClass().asInternalName();
        var s = new TreeSet<String>();
        c.findAttribute(Attributes.innerClasses()).ifPresent(a -> {
            for (var i : a.classes()) {
                boolean mine = i.innerClass().asInternalName().equals(self) || i.outerClass().map(x -> x.asInternalName().equals(self)).orElse(false);
                if (mine == own) s.add(inner(i));
            }
        });
        return s;
    }
    static String header(ClassModel m, boolean version) {
        return (version ? "v" + m.majorVersion() + "." + m.minorVersion() + " " : "") + Integer.toHexString(m.flags().flagsMask()) + " " + m.superclass().map(x -> x.asInternalName()).orElse("")
            + m.interfaces().stream().map(x -> x.asInternalName()).toList() + attrs(m) + " inner=" + inners(m, true);
    }
    static Map<String, String> members(ClassModel c, boolean priv) {
        Map<String, String> m = new TreeMap<>();
        for (var f : c.fields()) if (priv(f.fieldName().stringValue()) == priv)
            m.put(f.fieldName().stringValue() + ":" + f.fieldType().stringValue(), Integer.toHexString(f.flags().flagsMask()) + attrs(f));
        for (var f : c.methods()) if (priv(f.methodName().stringValue()) == priv)
            m.put(f.methodName().stringValue() + f.methodType().stringValue(), Integer.toHexString(f.flags().flagsMask()) + attrs(f));
        return m;
    }

    // ---- code rendering, independent of constant pool order

    static String[] code(MethodModel m) {
        var code = m.findAttribute(Attributes.code()).orElse(null);
        if (code == null) return null;
        var pos = new HashMap<Label, Integer>();
        var sb = new StringBuilder();
        var lines = new StringBuilder();
        int n = 0;
        for (var e : code) {
            if (e instanceof LabelTarget l) pos.put(l.label(), n);
            else if (e instanceof LineNumber l) lines.append(n).append(':').append(l.line()).append(' ');
            else if (e instanceof Instruction) n++;
        }
        for (var e : code) if (e instanceof Instruction i) {
            String op = i.opcode().name().replaceFirst("^LDC_W$", "LDC").replaceFirst("_W$", "");
            sb.append(op).append(switch (i) {
                case FieldInstruction f -> " " + f.owner().asInternalName() + "." + f.name().stringValue() + ":" + f.type().stringValue();
                case InvokeInstruction f -> " " + f.owner().asInternalName() + "." + f.name().stringValue() + f.type().stringValue();
                case InvokeDynamicInstruction d -> " " + d.name().stringValue() + d.type().stringValue() + " " + d.bootstrapMethod().owner().displayName() + "." + d.bootstrapMethod().methodName() + d.bootstrapArgs();
                case ConstantInstruction c -> " " + c.constantValue();
                case LoadInstruction l -> " " + l.slot();
                case StoreInstruction l -> " " + l.slot();
                case IncrementInstruction l -> " " + l.slot() + "+" + l.constant();
                case BranchInstruction b -> " ->" + pos.get(b.target());
                case TableSwitchInstruction s -> " " + s.lowValue() + ".." + s.highValue() + s.cases().stream().map(c -> c.caseValue() + "->" + pos.get(c.target())).toList() + pos.get(s.defaultTarget());
                case LookupSwitchInstruction s -> " " + s.cases().stream().map(c -> c.caseValue() + "->" + pos.get(c.target())).toList() + pos.get(s.defaultTarget());
                case NewObjectInstruction o -> " " + o.className().asInternalName();
                case NewReferenceArrayInstruction o -> " " + o.componentType().asInternalName();
                case NewPrimitiveArrayInstruction o -> " " + o.typeKind();
                case NewMultiArrayInstruction o -> " " + o.arrayType().asInternalName() + o.dimensions();
                case TypeCheckInstruction t -> " " + t.type().asInternalName();
                default -> "";
            }).append('\n');
        }
        for (var h : code.exceptionHandlers())
            sb.append("try ").append(pos.get(h.tryStart())).append("..").append(pos.get(h.tryEnd())).append(" -> ").append(pos.get(h.handler())).append(' ').append(h.catchType().map(x -> x.asInternalName()).orElse("any")).append('\n');
        return new String[] {sb.toString(), lines.toString()};
    }

    /** What two sets of classes differ in. `version` false: ignore class file versions (preview reference). */
    static String compare(Map<String, byte[]> mine, Map<String, byte[]> ref, URL[] classpath, boolean version, boolean dumpCode, Consumer<String> sink) {
        var counts = new TreeMap<String, Integer>();
        interface Out { void out(String kind, String cls, String rest); }
        Out o = (kind, cls, rest) -> { counts.merge(kind, 1, Integer::sum); sink.accept(kind + " " + cls + " " + rest.replace('\n', ' ').replace('\r', ' ')); };
        var loader = new Loader(mine, classpath);
        var resolver = ClassHierarchyResolver.ofResourceParsing((java.lang.constant.ClassDesc d) -> {
            String n = d.descriptorString();
            n = n.substring(1, n.length() - 1) + ".class";
            byte[] b = mine.get(n);
            return b != null ? new java.io.ByteArrayInputStream(b) : loader.getResourceAsStream(n);
        }).orElse(ClassHierarchyResolver.defaultResolver());
        var cf = ClassFile.of(ClassFile.ClassHierarchyResolverOption.of(resolver));
        int linked = 0, both = 0, sameCode = 0, sameLines = 0;
        for (var e : mine.entrySet()) {
            String n = e.getKey().substring(0, e.getKey().length() - 6);
            try {
                for (var v : cf.verify(e.getValue())) o.out("VERIFY", n, String.valueOf(v.getMessage()).lines().limit(3).reduce("", (x, y) -> x + " | " + y.strip()));
            } catch (Throwable t) { o.out("VERIFY", n, "crash " + t); }
            if (n.endsWith("module-info") || n.endsWith("package-info")) continue;
            try { loader.link(n.replace('/', '.')); linked++; }
            catch (Throwable t) { o.out("LINK", n, String.valueOf(t).lines().limit(4).reduce("", (x, y) -> x + " | " + y.strip())); }
        }
        for (String n : ref.keySet()) if (!mine.containsKey(n)) o.out("MISSING", n, "class");
        for (var e : mine.entrySet()) {
            byte[] r = ref.get(e.getKey());
            if (r == null) { o.out("EXTRA", e.getKey(), "class"); continue; }
            try {
                ClassModel m = cf.parse(e.getValue()), j = cf.parse(r);
                String n = m.thisClass().asInternalName();
                String mh = header(m, version), jh = header(j, version);
                if (!mh.equals(jh)) o.out("CLASS", n, "redeye{" + mh + "} javac{" + jh + "}");
                var mi = inners(m, false); var ji = inners(j, false);
                if (!mi.equals(ji)) o.out("INNERREF", n, "redeye" + mi + " javac" + ji);
                var mm = members(m, false); var jm = members(j, false);
                for (var x : jm.entrySet()) {
                    String v = mm.get(x.getKey());
                    if (v == null) o.out("MISSING", n, x.getKey() + " " + x.getValue());
                    else if (!v.equals(x.getValue())) o.out("ATTR", n, x.getKey() + " redeye{" + v + "} javac{" + x.getValue() + "}");
                }
                for (var x : mm.entrySet()) if (!jm.containsKey(x.getKey())) o.out("EXTRA", n, x.getKey() + " " + x.getValue());
                var mp = members(m, true); var jp = members(j, true);
                if (!mp.equals(jp)) o.out("SYNTH", n, "redeye" + mp + " javac" + jp);
                var codes = new HashMap<String, String[]>();
                for (var x : j.methods()) codes.put(x.methodName().stringValue() + x.methodType().stringValue(), code(x));
                for (var x : m.methods()) {
                    String key = x.methodName().stringValue() + x.methodType().stringValue();
                    String[] jc = codes.get(key), mc = code(x);
                    if (jc == null || mc == null) continue;
                    both++;
                    if (jc[0].equals(mc[0])) sameCode++;
                    else if (dumpCode) sink.accept("CODE " + n + " " + key + "\n--- redeye\n" + mc[0] + "--- javac\n" + jc[0]);
                    if (jc[1].equals(mc[1])) sameLines++;
                    else if (dumpCode) sink.accept("LINE " + n + " " + key + " redeye{" + mc[1].stripTrailing() + "} javac{" + jc[1].stripTrailing() + "}");
                }
            } catch (IllegalArgumentException | IllegalStateException x) { o.out("VERIFY", e.getKey(), "unparsable " + x); }
        }
        return "SUMMARY classes=" + mine.size() + "/" + ref.size() + " linked=" + linked + " " + counts + " code=" + sameCode + "/" + both + " lines=" + sameLines + "/" + both;
    }

    public static void main(String[] a) throws Exception {
        List<URL> urls = new ArrayList<>();
        if (a.length > 2) for (String s : a[2].split(":")) if (!s.isEmpty()) urls.add(Path.of(s).toUri().toURL());
        System.out.println(compare(read(Path.of(a[0])), read(Path.of(a[1])), urls.toArray(URL[]::new), true, Boolean.getBoolean("parity.code"), System.out::println));
    }
}

package q;

import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Optional;
import java.util.stream.Collectors;

import p.Anno;
import p.Element;
import p.Outer;

public class Caller {
    public static List<String> create(List<Element> infos) {
        // Mirrors MethodSignature.create: unbound method reference to a method declared
        // on a package-private interface (ElementBlueprint) in another package.
        return infos.stream()
                .map(Element::typeName)
                .collect(Collectors.toList());
    }

    public static List<String> findMethods(List<Optional<Anno>> items) {
        // Mirrors CustomMethods.findMethods: a method reference to a default method
        // declared on a package-private interface (AnnoBlueprint) in another package
        // sits between surrounding lambdas, shifting subsequent lambda$findMethods$N indices.
        return items.stream()
                .map(it -> {
                    List<String> values = it.flatMap(Anno::stringValues)
                            .orElseGet(Collections::emptyList);
                    return values.stream()
                            .map(v -> v.trim())
                            .collect(Collectors.joining(","));
                })
                .collect(Collectors.toList());
    }

    public static List<String> nestedMref(List<Outer.PubNested> items) {
        // Unbound method reference to a method declared on a package-private interface
        // nested inside a public class in another package.
        return items.stream()
                .map(Outer.PubNested::tag)
                .collect(Collectors.toList());
    }

    public static void main(String[] args) {
        Element el = new Element() {
            @Override
            public String typeName() {
                return "T";
            }

            @Override
            public String elementName() {
                return "e";
            }
        };
        Anno anno = new Anno() {
            @Override
            public String name() {
                return "A";
            }
        };
        System.out.println(create(Collections.singletonList(el)));
        System.out.println(findMethods(Arrays.asList(Optional.of(anno), Optional.<Anno>empty())));
        System.out.println(nestedMref(Collections.singletonList(Outer.make("n", 1))));
    }
}

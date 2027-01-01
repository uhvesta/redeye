package p;

import java.util.Collections;
import java.util.List;
import java.util.Optional;

interface AnnoBlueprint {
    default Optional<List<String>> stringValues() {
        return Optional.of(Collections.singletonList("v"));
    }
}

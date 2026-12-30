class Animal {
    final String name;

    Animal(String name) {
        this.name = name;
    }

    String speak() {
        return name + ":...";
    }
}

class Dog extends Animal {
    final int loudness;

    Dog(String name, int loudness) {
        super(name);
        this.loudness = loudness;
    }

    @Override
    String speak() {
        return super.speak() + "/woof(" + loudness + ")";
    }
}

class Main {
    public static void main(String[] args) {
        Animal a = new Animal("critter");
        Animal d = new Dog("rex", 3);
        System.out.println(a.speak());
        System.out.println(d.speak());
        System.out.println("inst:" + (d instanceof Dog) + "," + (a instanceof Dog));
        if (d instanceof Dog) {
            Dog dd = (Dog) d;
            System.out.println("cast:" + dd.loudness);
        }
    }
}

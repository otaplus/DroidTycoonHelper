plugins {
    id("com.android.application")
}

android {
    namespace = "com.droidtycoon.catalogo"
    compileSdk = 37

    defaultConfig {
        applicationId = "com.droidtycoon.catalogo"
        minSdk = 24
        targetSdk = 36
        versionCode = 1
        versionName = "1.0.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}

val syncSharedGameData by tasks.registering(Copy::class) {
    from(rootProject.file("../data/droids.json"))
    from(rootProject.file("../data/progression.json"))
    from(rootProject.file("../data/images")) {
        into("images")
    }
    into(layout.projectDirectory.dir("src/main/assets"))
}

tasks.named("preBuild") {
    dependsOn(syncSharedGameData)
}

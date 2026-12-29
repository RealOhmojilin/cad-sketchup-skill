# Runs inside SketchUp, started by su_run.py. Reads job.json beside it and always writes result.json.
require 'json'

module CadSketchupJob
  FOLDER = __dir__

  def self.mm(length)
    length.to_f.*(25.4).round(1)
  end

  def self.box(bounds)
    return nil if bounds.empty?
    { 'min' => bounds.min.to_a.map { |v| mm(v) }, 'max' => bounds.max.to_a.map { |v| mm(v) },
      'size' => [bounds.width, bounds.height, bounds.depth].map { |v| mm(v) } }
  end

  def self.container?(entity)
    entity.is_a?(Sketchup::Group) || entity.is_a?(Sketchup::ComponentInstance)
  end

  # Counts per definition are cached: [faces, instances by definition name]
  def self.tally(entities, cache = {})
    faces = 0
    names = Hash.new(0)
    entities.each do |e|
      if e.is_a?(Sketchup::Face)
        faces += 1
      elsif container?(e)
        inner = cache[e.definition] ||= tally(e.definition.entities, cache)
        names[e.definition.name] += 1 unless e.is_a?(Sketchup::Group)
        faces += inner[0]
        inner[1].each { |k, v| names[k] += v }
      end
    end
    [faces, names]
  end

  def self.report(model)
    top = model.entities.to_a
    faces, names = tally(model.entities)
    groups = top.select { |e| container?(e) }
    untagged = model.layers[0]
    tagged_raw = ([model.entities] + model.definitions.map(&:entities)).sum do |list|
      list.count { |e| (e.is_a?(Sketchup::Face) || e.is_a?(Sketchup::Edge)) && e.layer != untagged }
    end
    { 'sketchup' => Sketchup.version, 'bounds_mm' => box(model.bounds), 'faces_total' => faces,
      'top_level' => groups.length, 'top_level_loose' => top.count { |e| e.is_a?(Sketchup::Face) || e.is_a?(Sketchup::Edge) },
      'raw_geometry_on_tags' => tagged_raw, 'components' => names.sort.to_h,
      'tags' => model.layers.map { |l| [l.name, groups.count { |g| g.layer == l }] }.to_h,
      'scenes' => model.pages.map(&:name), 'materials' => model.materials.map(&:display_name),
      'items' => groups.map { |g| { 'name' => g.name, 'definition' => g.definition.name, 'tag' => g.layer.name }.merge(box(g.bounds) || {}) } }
  end

  # view.zoom_extents is unreliable in a hidden window, so the distance is computed here.
  def self.fit(model)
    camera, bounds = model.active_view.camera, model.bounds
    distance = bounds.diagonal / 2 / Math.sin((camera.perspective? ? camera.fov : 35).degrees / 2)
    eye = bounds.center.offset(Geom::Vector3d.new(-1, -1.4, 1.2), distance)
    model.active_view.camera = Sketchup::Camera.new(eye, bounds.center, Z_AXIS, true, camera.perspective? ? camera.fov : 35)
  end

  def self.images(model, job, result)
    model.options['PageOptions']['ShowTransition'] = false
    pages = model.pages.to_a
    pages = pages.select { |p| job['scenes'].include?(p.name) } if job['scenes']
    raise "No such scene. Available: #{model.pages.map(&:name).join(', ')}" if job['scenes'] && pages.length != job['scenes'].uniq.length
    pages = [nil] if pages.empty?
    pages.each_with_index do |page, index|
      if page
        model.pages.selected_page = page
      else
        fit(model)
      end
      label = page ? page.name.gsub(/[^\p{L}\p{N}_-]+/, '_') : 'view'
      file = File.join(job['images'], format('%02d_%s.png', index + 1, label))
      done = model.active_view.write_image(filename: file, width: job['width'], height: job['height'], antialias: true)
      (done && File.size?(file) ? result['images'] : result['failed_images']) << file
    end
  end

  def self.work(job)
    result = { 'ok' => false, 'images' => [], 'failed_images' => [] }
    model = Sketchup.active_model
    if job['empty']
      model.entities.clear!
      model.pages.to_a.each { |p| model.pages.erase(p) }
      model.definitions.purge_unused
      model.materials.purge_unused
      model.layers.purge_unused
    end
    load job['script'] if job['script']
    if job['save'] # save first: a failed picture must not cost the model
      model = Sketchup.active_model
      raise "SketchUp could not save #{job['save']}" unless model.save(job['save']) && File.size?(job['save'])
      result['saved'] = job['save']
    end
    result['report'] = report(model)
    images(model, job, result) if job['images']
    result['ok'] = result['failed_images'].empty?
    result
  rescue Exception => e # rubocop:disable Lint/RescueException -- nobody can see a dialog here
    result.merge('error' => "#{e.class}: #{e.message}", 'trace' => (e.backtrace || []).first(8))
  end

  def self.start
    File.write(File.join(FOLDER, 'started'), Sketchup.version)
    job = JSON.parse(File.read(File.join(FOLDER, 'job.json'), encoding: 'UTF-8'))
    result = work(job)
    temp = File.join(FOLDER, 'result.tmp')
    File.write(temp, JSON.pretty_generate(result), encoding: 'UTF-8')
    File.rename(temp, File.join(FOLDER, 'result.json'))
  ensure
    Process.exit!(0) # quit without the "save changes?" dialog
  end
end

CadSketchupJob.start

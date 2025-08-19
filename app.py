"""Flask web application for WebSpy"""

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_cors import CORS
import logging
from datetime import datetime, timedelta
import json

from config import Config
from database import Database
from scheduler import get_scheduler, run_analysis_task

# Setup logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(Config.LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# Create Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = Config.SECRET_KEY
CORS(app)

# Initialize database
db = Database()

# Initialize scheduler
scheduler = get_scheduler()


@app.route('/')
def index():
    """Home page with dashboard"""
    stats = db.get_statistics()
    websites = db.list_websites(active_only=True)
    recent_logs = db.get_logs(limit=10)
    scheduler_status = scheduler.get_status()
    
    return render_template(
        'index.html',
        stats=stats,
        websites=websites,
        logs=recent_logs,
        scheduler=scheduler_status
    )


@app.route('/api/dashboard')
def api_dashboard():
    """API endpoint for dashboard data"""
    stats = db.get_statistics()
    scheduler_status = scheduler.get_status()
    
    return jsonify({
        'stats': stats,
        'scheduler': scheduler_status
    })


# Website management routes
@app.route('/websites')
def list_websites():
    """List all websites"""
    websites = db.list_websites(active_only=False)
    
    # Add latest summary for each website
    for website in websites:
        latest_summary = db.get_latest_summary(website['id'])
        website['latest_summary'] = latest_summary
    
    return render_template('websites.html', websites=websites)


@app.route('/api/websites')
def api_list_websites():
    """API endpoint to list websites"""
    active_only = request.args.get('active_only', 'true').lower() == 'true'
    websites = db.list_websites(active_only=active_only)
    
    return jsonify(websites)


@app.route('/websites/add', methods=['GET', 'POST'])
def add_website():
    """Add new website"""
    if request.method == 'POST':
        domain = request.form.get('domain')
        name = request.form.get('name')
        description = request.form.get('description')
        
        if not domain:
            flash('Domain is required', 'error')
            return redirect(url_for('add_website'))
        
        try:
            website_id = db.add_website(domain, name, description)
            flash(f'Website {domain} added successfully', 'success')
            
            # Optionally run initial analysis
            if request.form.get('analyze_now'):
                run_analysis_task(website_id)
                flash('Initial analysis started', 'info')
            
            return redirect(url_for('view_website', website_id=website_id))
            
        except Exception as e:
            flash(f'Error adding website: {e}', 'error')
            return redirect(url_for('add_website'))
    
    return render_template('add_website.html')


@app.route('/api/websites', methods=['POST'])
def api_add_website():
    """API endpoint to add website"""
    data = request.json
    
    if not data or 'domain' not in data:
        return jsonify({'error': 'Domain is required'}), 400
    
    try:
        website_id = db.add_website(
            data['domain'],
            data.get('name'),
            data.get('description')
        )
        
        # Run initial analysis if requested
        if data.get('analyze_now'):
            run_analysis_task(website_id)
        
        return jsonify({
            'success': True,
            'website_id': website_id
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/websites/<int:website_id>')
def view_website(website_id):
    """View website details"""
    website = db.get_website(website_id)
    
    if not website:
        flash('Website not found', 'error')
        return redirect(url_for('list_websites'))
    
    # Get recent data
    search_results = db.get_search_results(website_id, days=30)
    summaries = db.get_summaries(website_id, days=30)
    logs = db.get_logs(website_id, limit=20)
    
    return render_template(
        'website_detail.html',
        website=website,
        search_results=search_results,
        summaries=summaries,
        logs=logs
    )


@app.route('/api/websites/<int:website_id>')
def api_get_website(website_id):
    """API endpoint to get website details"""
    website = db.get_website(website_id)
    
    if not website:
        return jsonify({'error': 'Website not found'}), 404
    
    # Get additional data
    days = int(request.args.get('days', 30))
    website['search_results'] = db.get_search_results(website_id, days)
    website['summaries'] = db.get_summaries(website_id, days)
    website['latest_summary'] = db.get_latest_summary(website_id)
    
    return jsonify(website)


@app.route('/websites/<int:website_id>/edit', methods=['GET', 'POST'])
def edit_website(website_id):
    """Edit website"""
    website = db.get_website(website_id)
    
    if not website:
        flash('Website not found', 'error')
        return redirect(url_for('list_websites'))
    
    if request.method == 'POST':
        updates = {
            'name': request.form.get('name'),
            'description': request.form.get('description'),
            'is_active': request.form.get('is_active') == 'on'
        }
        
        if db.update_website(website_id, **updates):
            flash('Website updated successfully', 'success')
            return redirect(url_for('view_website', website_id=website_id))
        else:
            flash('Failed to update website', 'error')
    
    return render_template('edit_website.html', website=website)


@app.route('/api/websites/<int:website_id>', methods=['PUT'])
def api_update_website(website_id):
    """API endpoint to update website"""
    data = request.json
    
    if db.update_website(website_id, **data):
        return jsonify({'success': True})
    else:
        return jsonify({'error': 'Failed to update'}), 500


@app.route('/websites/<int:website_id>/delete', methods=['POST'])
def delete_website(website_id):
    """Delete website"""
    if db.delete_website(website_id):
        flash('Website deleted successfully', 'success')
    else:
        flash('Failed to delete website', 'error')
    
    return redirect(url_for('list_websites'))


@app.route('/api/websites/<int:website_id>', methods=['DELETE'])
def api_delete_website(website_id):
    """API endpoint to delete website"""
    if db.delete_website(website_id):
        return jsonify({'success': True})
    else:
        return jsonify({'error': 'Failed to delete'}), 500


# Analysis routes
@app.route('/analyze/<int:website_id>', methods=['POST'])
def analyze_website(website_id):
    """Trigger analysis for a website"""
    result = run_analysis_task(website_id)
    
    if result.get('success'):
        flash('Analysis completed successfully', 'success')
    else:
        flash('Analysis failed', 'error')
    
    return redirect(url_for('view_website', website_id=website_id))


@app.route('/api/analyze/<int:website_id>', methods=['POST'])
def api_analyze_website(website_id):
    """API endpoint to trigger analysis"""
    result = run_analysis_task(website_id)
    return jsonify(result)


@app.route('/analyze/all', methods=['POST'])
def analyze_all():
    """Trigger analysis for all websites"""
    result = run_analysis_task()
    
    flash(f"Analysis completed: {result.get('success', 0)} succeeded, {result.get('failed', 0)} failed", 'info')
    
    return redirect(url_for('index'))


@app.route('/api/analyze/all', methods=['POST'])
def api_analyze_all():
    """API endpoint to analyze all websites"""
    result = run_analysis_task()
    return jsonify(result)


# Scheduler routes
@app.route('/scheduler/start', methods=['POST'])
def start_scheduler():
    """Start the scheduler"""
    scheduler.start()
    flash('Scheduler started', 'success')
    return redirect(url_for('index'))


@app.route('/api/scheduler/start', methods=['POST'])
def api_start_scheduler():
    """API endpoint to start scheduler"""
    scheduler.start()
    return jsonify({'success': True})


@app.route('/scheduler/stop', methods=['POST'])
def stop_scheduler():
    """Stop the scheduler"""
    scheduler.stop()
    flash('Scheduler stopped', 'success')
    return redirect(url_for('index'))


@app.route('/api/scheduler/stop', methods=['POST'])
def api_stop_scheduler():
    """API endpoint to stop scheduler"""
    scheduler.stop()
    return jsonify({'success': True})


@app.route('/api/scheduler/status')
def api_scheduler_status():
    """API endpoint to get scheduler status"""
    return jsonify(scheduler.get_status())


# Logs route
@app.route('/logs')
def view_logs():
    """View analysis logs"""
    website_id = request.args.get('website_id', type=int)
    limit = request.args.get('limit', 100, type=int)
    
    logs = db.get_logs(website_id, limit)
    websites = db.list_websites(active_only=False)
    
    return render_template(
        'logs.html',
        logs=logs,
        websites=websites,
        selected_website_id=website_id
    )


@app.route('/api/logs')
def api_get_logs():
    """API endpoint to get logs"""
    website_id = request.args.get('website_id', type=int)
    limit = request.args.get('limit', 100, type=int)
    
    logs = db.get_logs(website_id, limit)
    return jsonify(logs)


# Error handlers
@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors"""
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Not found'}), 404
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors"""
    logger.error(f"Internal error: {error}")
    
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Internal server error'}), 500
    return render_template('500.html'), 500


# CLI commands
@app.cli.command()
def init_db():
    """Initialize the database"""
    db.init_db()
    print("Database initialized")


@app.cli.command()
def run_analysis():
    """Run analysis for all websites"""
    result = run_analysis_task()
    print(f"Analysis result: {result}")


if __name__ == '__main__':
    # Start scheduler when running directly
    scheduler.start()
    
    # Run Flask app
    app.run(
        host=Config.FLASK_HOST,
        port=Config.FLASK_PORT,
        debug=Config.FLASK_DEBUG
    )